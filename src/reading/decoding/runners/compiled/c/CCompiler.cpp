#include "reading/decoding/runners/compiled/c/CCompiler.hpp"
#include "reading/decoding/runners/compiled/BackgroundCompilation.hpp"

#include <atomic>
#include <bit>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <dlfcn.h>
#include <filesystem>
#include <fstream>
#include <mutex>
#include <optional>
#include <signal.h>
#include <spawn.h>
#include <sstream>
#include <string>
#include <sys/wait.h>
#include <thread>
#include <unistd.h>
#include <unordered_map>

extern char** environ;

namespace traceschema {

static const char* const store_types[] = {"", "unsigned char", "unsigned short", "", "unsigned int",
                                          "", "", "", "u64"};

// C source specialized to one plan; it contains only numeric constants from the schema. A
// dictionary step becomes an array d<step> of its values, so the source, which keys the cache,
// includes them.
static std::string generate_decoder_source(const DecodePlan& plan) {
    std::ostringstream out;
    out << std::hex << "typedef unsigned long long u64;\n";
    const auto steps = plan.get_steps();
    for (std::size_t index = 0; index < steps.size(); ++index) {
        const auto& source = steps[index].source;
        if (!source.dictionary) continue;
        out << "static const u64 d" << index << "[] = {";
        for (std::uint64_t code = 0; code <= source.maximum_offset; ++code)
            out << (code % 8 == 0 ? "\n    " : " ") << "0x" << source.dictionary[code] << "ull,";
        out << "\n};\n";
    }
    out << "int decode(const unsigned char* r, unsigned char* const* t) {\n    u64 w, c";
    const auto type_step = plan.get_type_step();
    const auto peer_step = plan.get_peer_step();
    const bool send_check = type_step && peer_step && steps[*peer_step].source.wildcard;
    if (send_check) out << ", type, peer";
    out << ";\n";
    for (std::size_t index = 0; index < steps.size(); ++index) {
        const auto& [source, destination] = steps[index];
        out << "    __builtin_memcpy(&w, r + 0x" << source.first_byte << ", 8);\n";
        if constexpr (std::endian::native == std::endian::big) out << "    w = __builtin_bswap64(w);\n";
        out << "    c = ((w >> 0x" << unsigned(source.shift) << ")";
        if (source.spill) out << " | ((u64)r[0x" << source.first_byte + 8 << "] << 0x" << 64 - source.shift << ")";
        out << ") & 0x" << source.mask << "ull;\n";
        if (send_check && index == type_step) out << "    type = c;\n";
        if (send_check && index == peer_step) out << "    peer = c;\n";
        // Turns a valid code into its value.
        std::ostringstream to_value;
        to_value << std::hex;
        if (source.dictionary) to_value << "c = d" << index << "[c];";
        else if (source.base != 0) to_value << "c += 0x" << source.base << "ull;";
        if (source.maximum_offset != source.mask) {
            out << "    if (c > 0x" << source.maximum_offset << "ull) ";
            if (source.wildcard)
                out << "{ if (c != 0x" << source.maximum_offset + 1 << "ull) return 0; c = 0x"
                    << destination.wildcard_value << "ull; } else { " << to_value.str() << " }\n";
            else out << "return 0;\n    " << to_value.str() << "\n";
        } else if (!to_value.str().empty()) out << "    " << to_value.str() << "\n";
        out << "    { " << store_types[destination.size] << " v = (" << store_types[destination.size] << ")c; "
            << "__builtin_memcpy(t[" << unsigned(std::to_underlying(destination.target)) << "] + 0x"
            << destination.offset << ", &v, " << unsigned(destination.size) << "); }\n";
    }
    if (send_check) {
        const auto& type = steps[*type_step].source;
        const auto& peer = steps[*peer_step].source;
        out << "    if (type + 0x" << type.base << "ull == 0x" << unsigned(OperationType::Send)
            << " && peer == 0x" << peer.maximum_offset + 1 << "ull) return 0;\n";
    }
    out << "    return 1;\n}\n";
    return out.str();
}

static std::uint64_t fnv1a(std::string_view text) {
    std::uint64_t hash = 0xcbf29ce484222325ull;
    for (const unsigned char c : text) hash = (hash ^ c) * 0x100000001b3ull;
    return hash;
}

static std::filesystem::path get_cache_directory() {
    if (const char* path = std::getenv("LOGGOPSIM_JIT_CACHE")) return path;
    if (const char* path = std::getenv("XDG_CACHE_HOME")) return std::filesystem::path(path) / "loggopsim-jit";
    if (const char* home = std::getenv("HOME")) return std::filesystem::path(home) / ".cache" / "loggopsim-jit";
    return {}; // A shared directory such as /tmp would let other users plant libraries.
}

static const char* const compiler_flags[] = {"-O2", "-shared", "-fPIC", "-x", "c"};

static const char* get_compiler() {
    const char* const compiler = std::getenv("LOGGOPSIM_JIT_CC");
    return compiler ? compiler : "cc";
}

bool has_c_compiler() {
    const std::string compiler = get_compiler();
    if (compiler.find('/') != std::string::npos) return access(compiler.c_str(), X_OK) == 0;
    const char* const path = std::getenv("PATH");
    for (std::string_view directories = path ? path : ""; !directories.empty();) {
        const auto colon = directories.find(':');
        const auto directory = directories.substr(0, colon);
        if (!directory.empty() && access((std::string(directory) + "/" + compiler).c_str(), X_OK) == 0) return true;
        directories = colon == std::string_view::npos ? std::string_view{} : directories.substr(colon + 1);
    }
    return false;
}

namespace {

// Where a plan's library is cached: the key hashes the source, compiler and flags.
struct CacheEntry {
    const char* compiler;
    std::string source;
    std::string name;
    std::filesystem::path directory;
    std::filesystem::path library;
};

// Nothing if there is no usable cache directory.
std::optional<CacheEntry> locate(const DecodePlan& plan) {
    CacheEntry entry{get_compiler(), generate_decoder_source(plan), {}, get_cache_directory(), {}};
    if (entry.directory.empty()) return std::nullopt;
    auto key = entry.source + entry.compiler;
    for (const char* flag : compiler_flags) key += flag;
    char name[17];
    std::snprintf(name, sizeof(name), "%016llx", static_cast<unsigned long long>(fnv1a(key)));
    entry.name = name;
    std::error_code error;
    std::filesystem::create_directories(entry.directory, error);
    entry.library = entry.directory / (entry.name + ".so");
    return entry;
}

// Loads a cached library, at most once per process; empty if it cannot be loaded.
CompiledCode load(const std::filesystem::path& library) {
    static std::mutex mutex;
    static std::unordered_map<std::string, std::weak_ptr<void>> loaded;
    const std::lock_guard lock(mutex);
    auto& cached = loaded[library.string()];
    auto owner = cached.lock();
    if (!owner) {
        void* handle = dlopen(library.c_str(), RTLD_NOW | RTLD_LOCAL);
        if (!handle) return {};
        owner = std::shared_ptr<void>(handle, [](void* library) { dlclose(library); });
        cached = owner;
    }
    const auto function = reinterpret_cast<CompiledRunner::Function>(dlsym(owner.get(), "decode"));
    if (!function) return {};
    return {function, std::move(owner)};
}

CompiledCode load_if_cached(const CacheEntry& entry) {
    std::error_code error;
    return std::filesystem::exists(entry.library, error) ? load(entry.library) : CompiledCode{};
}

// One run of the compiler, as a child process that the reader does not wait for. It builds beside
// the cache entry and replaces it atomically only after successful compilation, so a stale,
// truncated or incompatible entry never permanently disables the compiler, and an interrupted
// compilation never leaves a half-written entry.
//
// A thread waits for the compiler and loads the library, so the reader never blocks: loading a
// library the process has not loaded before can take long (macOS checks a new file first, up to
// a few hundred milliseconds), and the reader only polls whether everything is done.
class CCompilation final : public BackgroundCompilation {
public:
    explicit CCompilation(CacheEntry entry) : entry_(std::move(entry)) {
        static std::atomic<unsigned> sequence{0};
        const auto unique = entry_.name + "." + std::to_string(getpid()) + "." + std::to_string(sequence++);
        source_path_ = entry_.directory / (unique + ".c");
        temporary_ = entry_.directory / (unique + ".so");
        std::ofstream(source_path_) << entry_.source;
        const std::string source = source_path_.string(), output = temporary_.string();
        const char* argv[] = {entry_.compiler, compiler_flags[0], compiler_flags[1], compiler_flags[2],
                              compiler_flags[3], compiler_flags[4], "-o", output.c_str(), source.c_str(), nullptr};
        // The compiler runs in its own process group, so that stopping it also stops the processes it
        // starts (cc1, as, ld), which would otherwise go on reading the deleted source.
        posix_spawnattr_t attributes;
        posix_spawnattr_init(&attributes);
        posix_spawnattr_setflags(&attributes, POSIX_SPAWN_SETPGROUP);
        posix_spawnattr_setpgroup(&attributes, 0);
        const int spawned =
            posix_spawnp(&child_, entry_.compiler, nullptr, &attributes, const_cast<char**>(argv), environ);
        posix_spawnattr_destroy(&attributes);
        if (spawned != 0) {
            exited_ = true; // there is no compiler to stop; kill(-0) would hit this process's own group
            finish(false, false);
            done_.store(true, std::memory_order_release);
            return;
        }
        waiter_ = std::thread([this] { wait_and_load(); });
    }
    CCompilation(const CCompilation&) = delete;
    CCompilation& operator=(const CCompilation&) = delete;
    // A compilation still running when the run ends is not needed any more: the compiler is
    // stopped, and a library it has just finished is cached but not loaded.
    ~CCompilation() override {
        {
            const std::lock_guard lock(mutex_);
            cancelled_ = true;
            if (!exited_) kill(-child_, SIGKILL); // the whole process group, see the constructor
        }
        if (waiter_.joinable()) waiter_.join();
    }

    [[nodiscard]] std::optional<CompiledCode> poll() override {
        if (!done_.load(std::memory_order_acquire)) return std::nullopt; // still compiling or loading
        return result_;
    }
    [[nodiscard]] std::string_view get_name() const override { return "jit"; }

    // Waits until the compiler has finished and the library is loaded.
    [[nodiscard]] CompiledCode wait() {
        if (waiter_.joinable()) waiter_.join();
        return *result_;
    }

private:
    void wait_and_load() {
        // Waits without reaping the compiler, so that its process ID, and with it the process
        // group the destructor kills, cannot be reused before exited_ is set.
        siginfo_t info{};
        while (waitid(P_PID, child_, &info, WEXITED | WNOWAIT) == -1 && errno == EINTR) {}
        bool load_library;
        {
            const std::lock_guard lock(mutex_);
            exited_ = true;
            load_library = !cancelled_;
        }
        int status = 0;
        pid_t waited;
        while ((waited = waitpid(child_, &status, 0)) == -1 && errno == EINTR) {}
        finish(waited == child_ && WIFEXITED(status) && WEXITSTATUS(status) == 0, load_library);
        done_.store(true, std::memory_order_release);
    }

    void finish(bool compiled, bool load_library) {
        std::error_code error;
        std::filesystem::remove(source_path_, error);
        if (compiled) std::filesystem::rename(temporary_, entry_.library, error);
        if (!compiled || error) {
            std::filesystem::remove(temporary_, error);
            result_ = CompiledCode{};
            return;
        }
        result_ = load_library ? load(entry_.library) : CompiledCode{};
    }

    CacheEntry entry_;
    std::filesystem::path source_path_, temporary_;
    pid_t child_ = 0;
    std::optional<CompiledCode> result_; // written by the waiter before done_ is set
    std::atomic<bool> done_{false};
    std::mutex mutex_;       // orders the destructor's kill against the compiler's exit
    bool exited_ = false;    // the compiler has exited; its process group must not be killed
    bool cancelled_ = false; // the destructor runs: do not load the library
    std::thread waiter_;     // last: starts after the members it uses are initialized
};

} // namespace

CompiledCode load_cached_c(const DecodePlan& plan) {
    const auto entry = locate(plan);
    return entry ? load_if_cached(*entry) : CompiledCode{};
}

std::unique_ptr<BackgroundCompilation> start_c_compilation(const DecodePlan& plan) {
    auto entry = locate(plan);
    if (!entry) return nullptr;
    return std::make_unique<CCompilation>(std::move(*entry));
}

CompiledCode compile_with_c(const DecodePlan& plan) {
    auto entry = locate(plan);
    if (!entry) return {};
    if (auto cached = load_if_cached(*entry)) return cached;
    return CCompilation(std::move(*entry)).wait();
}

} // namespace traceschema
