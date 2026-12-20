#include "conversion/goal_parsing/ParallelGoalReader.hpp"
#include "conversion/RankTasks.hpp"

#include <algorithm>
#include <cstdio>
#include <exception>
#include <stdexcept>
#include <system_error>

#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>


namespace {

// Bytes the scanner may read past the '\n' sentinel at end of input.
constexpr std::size_t tail_padding = 64;

[[noreturn]] void throw_system_error(const std::string& what) {
    throw std::system_error(errno, std::generic_category(), what);
}

// Returns the offset of the next brace outside comments, or npos.
// Comments are skipped exactly as the scanner does: "//" up to the newline, "/*" up to "*/".
// In valid GOAL, '/' only starts comments, '{' only opens rank blocks and '}' only closes them;
// for invalid input the scanner reports the error before reaching a misplaced brace.
std::size_t find_brace(std::string_view text, std::size_t position, char brace) {
    constexpr auto npos = std::string_view::npos;
    auto close = text.find(brace, position);
    while (close != npos) {
        // memchr-based searches; most blocks contain no '/' at all.
        const auto slash = text.substr(position, close - position).find('/');
        if (slash == npos) return close;
        const auto comment = position + slash;
        const char next = comment + 1 < text.size() ? text[comment + 1] : '\0';
        if (next == '/') {
            const auto line_end = text.find('\n', comment + 2);
            position = line_end == npos ? text.size() : line_end + 1;
        } else if (next == '*') {
            const auto comment_end = text.find("*/", comment + 2);
            position = comment_end == npos ? text.size() : comment_end + 2;
        } else {
            position = comment + 1;
        }
        if (close < position) close = text.find(brace, position);
    }
    return npos;
}

// Returns the offset just past the next '}' outside comments, or npos.
std::size_t find_block_end(std::string_view text, std::size_t position) {
    const auto close = find_brace(text, position, '}');
    return close == std::string_view::npos ? close : close + 1;
}

// Prints a syntax error's source excerpt, as the sequential reader does, then rethrows.
[[noreturn]] void rethrow_reported(std::exception_ptr error) {
    try {
        std::rethrow_exception(error);
    } catch (const goal_parsing::GoalSyntaxError& syntax_error) {
        std::fputs(syntax_error.diagnostic().c_str(), stderr);
        throw;
    }
}

} // namespace

struct ParallelGoalReader::MappedFile {
    void* data = nullptr;
    std::size_t size = 0;

    explicit MappedFile(const std::string& path) {
        const int descriptor = open(path.c_str(), O_RDONLY);
        if (descriptor < 0) throw std::runtime_error("Couldn't open input file " + path);
        struct stat status{};
        if (fstat(descriptor, &status) != 0) {
            close(descriptor);
            throw_system_error("Cannot inspect " + path);
        }
        size = static_cast<std::size_t>(status.st_size);
        if (size != 0) {
            data = mmap(nullptr, size, PROT_READ, MAP_PRIVATE, descriptor, 0);
            if (data == MAP_FAILED) {
                data = nullptr;
                close(descriptor);
                throw_system_error("Cannot map " + path);
            }
        }
        close(descriptor);
    }
    ~MappedFile() {
        if (data) munmap(data, size);
    }
    MappedFile(const MappedFile&) = delete;
    MappedFile& operator=(const MappedFile&) = delete;
};

bool ParallelGoalReader::supports(const std::string& path) {
    struct stat status{};
    return stat(path.c_str(), &status) == 0 && S_ISREG(status.st_mode);
}

int ParallelGoalReader::get_thread_count(int threads) {
    return rank_tasks::get_thread_count(threads);
}

ParallelGoalReader::ParallelGoalReader(const std::string& path,
                                       std::vector<traceschema::FieldValueInfo> custom_fields)
    : fields_(std::move(custom_fields)), file_(std::make_unique<MappedFile>(path)) {
    text_ = {static_cast<const char*>(file_->data), file_->size};
    find_block_ends(1);
    if (const auto num_ranks = read_declared_num_ranks()) {
        num_ranks_ = *num_ranks;
    } else {
        goal_parsing::ParsedRankBlock first;
        try {
            first = parse_block(0, 0);
        } catch (...) {
            rethrow_reported(std::current_exception());
        }
        // Same checks, in the same order, as GoalReader::read_rank.
        if (first.num_ranks == 0) throw std::invalid_argument("Number of ranks undefined");
        if (first.rank != 0) throw std::invalid_argument("Rank blocks must be numbered consecutively from zero");
        num_ranks_ = first.num_ranks;
        first_rank_ = std::move(first.graph);
        first_rank_->SetRank(0);
        first_rank_->SetNumRanks(num_ranks_);
    }
    // Later blocks are not needed: the sequential reader stops after num_ranks blocks.
    find_block_ends(num_ranks_);
}

std::optional<std::uint32_t> ParallelGoalReader::read_declared_num_ranks() const {
    const auto block = block_text(0);
    const auto open = find_brace(block, 0, '{');
    if (open == std::string_view::npos) return std::nullopt;
    // The text before rank 0's opening brace, as an empty rank block.
    const auto header = std::string(block.substr(0, open + 1)) + "\n}";
    try {
        const auto parsed = goal_parsing::parse_rank_block(fields_, header, 0, {});
        if (parsed.rank == 0 && parsed.num_ranks != 0) return parsed.num_ranks;
    } catch (const std::exception&) {
        // Parsing rank 0 whole reports the error.
    }
    return std::nullopt;
}

std::uint64_t ParallelGoalReader::get_largest_rank_bytes() const {
    std::uint64_t largest = 0;
    for (std::uint32_t block = 0; block <= block_ends_.size(); ++block)
        largest = std::max<std::uint64_t>(largest, block_text(block).size());
    return largest;
}

std::string_view ParallelGoalReader::block_text(std::uint32_t index) const {
    const auto begin = index == 0 ? 0 : block_ends_[index - 1];
    return index < block_ends_.size() ? text_.substr(begin, block_ends_[index] - begin)
                                       : std::string_view(tail_).substr(0, tail_.size() - tail_padding);
}

ParallelGoalReader::~ParallelGoalReader() = default;

void ParallelGoalReader::find_block_ends(std::size_t count) {
    auto position = block_ends_.empty() ? 0 : block_ends_.back();
    while (block_ends_.size() < count) {
        const auto end = find_block_end(text_, position);
        if (end == std::string_view::npos) break;
        block_ends_.push_back(end);
        position = end;
    }
    if (block_ends_.size() < count) {
        tail_.assign(text_.substr(position));
        tail_.push_back('\n');
        tail_.append(tail_padding, '\0');
    }
}

goal_parsing::ParsedRankBlock ParallelGoalReader::parse_block(std::uint32_t index,
                                                              std::uint32_t num_ranks) const {
    const auto begin = index == 0 ? 0 : block_ends_[index - 1];
    return goal_parsing::parse_rank_block(fields_, block_text(index), num_ranks, text_.substr(0, begin));
}

std::unique_ptr<Goal> ParallelGoalReader::read_rank(std::uint32_t rank) {
    if (rank == 0 && first_rank_) return std::move(first_rank_);
    auto block = parse_block(rank, num_ranks_);
    if (block.num_ranks != num_ranks_)
        throw std::invalid_argument("num_ranks is redeclared with a different value inside the schedule");
    if (block.rank != rank) throw std::invalid_argument("Rank blocks must be numbered consecutively from zero");
    block.graph->SetRank(rank);
    block.graph->SetNumRanks(num_ranks_);
    return std::move(block.graph);
}

void ParallelGoalReader::read_all(int threads, const RankCallbacks& callbacks) {
    // Blocks past the last closing brace are all the incomplete tail; parsing it once
    // reports the same error the sequential reader hits there.
    const auto count = static_cast<std::uint32_t>(std::min<std::size_t>(num_ranks_, block_ends_.size() + 1));
    // Each rank's graph lives from its parse until it is finished.
    std::vector<std::unique_ptr<Goal>> graphs(count);
    try {
        // Ranks of little text are parsed together, so that each task a thread takes is worth
        // handing out; a rank is parsed on one thread, so a large one is a task of its own.
        constexpr std::uint64_t bytes_per_task = std::uint64_t{1} << 16;
        rank_tasks::run_pieces(count, threads, {
            .get_work = [&](std::uint32_t rank) { return std::min<std::uint64_t>(block_text(rank).size(), bytes_per_task); },
            .work_per_task = bytes_per_task,
            .process = [&](std::uint32_t rank, std::uint32_t, int thread) {
                auto graph = read_rank(rank);
                if (callbacks.analyse) callbacks.analyse(thread, *graph);
                if (callbacks.finish) graphs[rank] = std::move(graph);
            },
            .finish = callbacks.finish ? std::function<void(std::uint32_t)>([&](std::uint32_t rank) {
                const auto graph = std::move(graphs[rank]);
                callbacks.finish(*graph);
            }) : std::function<void(std::uint32_t)>{},
        });
    } catch (...) {
        rethrow_reported(std::current_exception());
    }
    if (count < num_ranks_)
        throw std::invalid_argument("Unexpected end of input: missing rank or closing bracket");
}
