// latency_sweep: one recorded LogGOPSim run, computed again for many network settings at once.
// See README.md in this directory. Prints one JSON object; --csv writes every setting's result.
#include "Program.hpp"

#include <algorithm>
#include <charconv>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <omp.h>
#include <stdexcept>

using namespace latency_sweep;

namespace {

constexpr const char* usage = R"(usage: latency_sweep --recording FILE [options]
  --recording FILE     written by LogGOPSim with LOGGOPSIM_RECORD_EVENTS=FILE (apply_recorder.py)
  --L --o --g --G --O  a value, a list a,b,c, or a range FIRST:LAST:COUNT, with :log for even ratios
                       (default 2500 1500 1000 6 0); several ranges give every combination
  --device gpu|cpu|both   (default gpu; both checks that the results are the same)
  --threads N          CPU threads (default: OMP_NUM_THREADS, else the CPUs this process may use)
  --batch N            settings a CPU thread computes at a time (default: as many as fit its cache, 16 to 64)
  --per-pass N         settings the GPU computes at a time (default: as many as it has room for)
  --gpu-memory MIB     use at most this much GPU memory
  --gpu-slots N        slots for messages in flight (default: chosen from the recording)
  --reps N             repeat and report every time (default 1)
  --csv FILE           L,o,g,G,O,finish (ns) for every setting
  --hosts              compare or write (--csv) every host's last clock too
)";

std::vector<std::uint32_t> parse_values(const std::string& text) {
    const auto number = [&](std::string_view part) {
        double value = 0;
        const auto [end, error] = std::from_chars(part.data(), part.data() + part.size(), value);
        if (error != std::errc{} || end != part.data() + part.size() || value < 0 || value > 4294967295.0)
            throw std::runtime_error("not a value, list or range: " + text);
        return value;
    };
    const auto split = [](std::string_view all, char separator) {
        std::vector<std::string_view> parts;
        for (std::size_t start = 0; start <= all.size();) {
            const auto end = std::min(all.find(separator, start), all.size());
            parts.push_back(all.substr(start, end - start));
            start = end + 1;
        }
        return parts;
    };
    std::vector<std::uint32_t> values;
    for (const auto part : split(text, ',')) {
        const auto range = split(part, ':');
        if (range.size() == 1) {
            values.push_back(static_cast<std::uint32_t>(number(range[0])));
            continue;
        }
        const bool log = range.size() == 4 && range[3] == "log";
        if (range.size() != 3 && !log) throw std::runtime_error("not a range: " + text);
        const double first = number(range[0]), last = number(range[1]), count = number(range[2]);
        if (count < 1 || (log && first <= 0)) throw std::runtime_error("not a range: " + text);
        for (double i = 0; i < count; ++i) {
            const double part_of = count == 1 ? 0 : i / (count - 1);
            values.push_back(static_cast<std::uint32_t>(
                std::llround(log ? first * std::pow(last / first, part_of) : first + (last - first) * part_of)));
        }
    }
    return values;
}

void print_list(const char* name, const std::vector<double>& values) {
    std::printf(",\"%s\":[", name);
    for (std::size_t i = 0; i < values.size(); ++i) std::printf("%s%.6f", i ? "," : "", values[i]);
    std::printf("]");
}

int run(int argc, char** argv) {
    std::map<std::string, std::string> options{{"L", "2500"}, {"o", "1500"}, {"g", "1000"}, {"G", "6"}, {"O", "0"},
                                               {"device", "gpu"}, {"batch", "0"}, {"per-pass", "0"},
                                               {"gpu-memory", "0"}, {"gpu-slots", "0"}, {"reps", "1"}, {"threads", "0"}};
    bool hosts = false;
    for (int i = 1; i < argc; ++i) {
        const std::string argument = argv[i];
        if (argument == "--hosts") {
            hosts = true;
            continue;
        }
        if (argument == "--help" || argument == "-h") {
            std::cout << usage;
            return 0;
        }
        static const char* const known[] = {"recording", "L", "o", "g", "G", "O", "device", "threads", "batch",
                                            "per-pass", "gpu-memory", "gpu-slots", "reps", "csv"};
        const bool is_known = argument.starts_with("--") &&
                              std::ranges::any_of(known, [&](const char* name) { return argument.substr(2) == name; });
        if (!is_known || i + 1 == argc) throw std::runtime_error("unknown or incomplete option " + argument + "\n" + usage);
        options[argument.substr(2)] = argv[++i];
    }
    if (!options.contains("recording")) throw std::runtime_error(usage);
    const auto& device = options["device"];
    if (device != "gpu" && device != "cpu" && device != "both") throw std::runtime_error("--device gpu, cpu or both");

    Settings settings;
    for (const auto L : parse_values(options["L"]))
        for (const auto o : parse_values(options["o"]))
            for (const auto g : parse_values(options["g"]))
                for (const auto G : parse_values(options["G"]))
                    for (const auto O : parse_values(options["O"])) {
                        settings.L.push_back(L);
                        settings.o.push_back(o);
                        settings.g.push_back(g);
                        settings.G.push_back(G);
                        settings.O.push_back(O);
                    }

    const auto load_start = std::chrono::steady_clock::now();
    const auto program = read_recording(options["recording"]);
    const double load_seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - load_start).count();

    const int reps = std::stoi(options["reps"]);
    // Not std::thread::hardware_concurrency(): inside a Slurm job it counts the whole node.
    const int threads = options["threads"] == "0" ? omp_get_max_threads() : std::stoi(options["threads"]);
    const auto name = options["recording"].substr(options["recording"].find_last_of('/') + 1);
    std::printf("{\"recording\":\"%s\",\"hosts\":%u,\"cpus\":%u,\"nics\":%u,\"events\":%llu,\"messages\":%llu,"
                "\"instructions\":%zu,\"settings\":%zu,\"load_seconds\":%.6f", name.c_str(), program.hosts, program.cpus,
                program.nics, static_cast<unsigned long long>(program.events),
                static_cast<unsigned long long>(program.messages), program.instructions.size(), settings.size(), load_seconds);
    Result gpu, cpu;
    if (device != "cpu") {
        const auto gpu_name = describe_gpu();
        if (gpu_name.empty()) throw std::runtime_error("no CUDA GPU (or a build without CUDA): use --device cpu");
        GpuOptions gpu_options;
        gpu_options.settings_per_pass = std::stoul(options["per-pass"]);
        gpu_options.memory_bytes = std::stoull(options["gpu-memory"]) << 20;
        gpu_options.slots = std::stoull(options["gpu-slots"]);
        gpu_options.with_hosts = hosts;
        std::vector<double> seconds, uploads;
        for (int rep = 0; rep < reps; ++rep) {
            gpu = replay_on_gpu(program, settings, gpu_options);
            seconds.push_back(gpu.seconds);
            uploads.push_back(gpu.upload_seconds);
        }
        std::printf(",\"gpu\":\"%s\",\"gpu_passes\":%u,\"gpu_launches\":%u,\"gpu_slots\":%llu,\"gpu_bytes\":%llu",
                    gpu_name.c_str(), gpu.passes, gpu.launches, static_cast<unsigned long long>(gpu.slots),
                    static_cast<unsigned long long>(gpu.bytes));
        print_list("gpu_seconds", seconds);
        print_list("gpu_upload_seconds", uploads);
    }
    if (device != "gpu") {
        auto ordered = program;
        assign_slots(ordered, 0);
        std::vector<double> seconds;
        for (int rep = 0; rep < reps; ++rep) {
            cpu = replay_on_cpu(ordered, settings, threads, std::stoul(options["batch"]), hosts);
            seconds.push_back(cpu.seconds);
        }
        std::printf(",\"cpu_threads\":%d,\"cpu_slots\":%llu,\"cpu_bytes\":%llu", threads,
                    static_cast<unsigned long long>(cpu.slots), static_cast<unsigned long long>(cpu.bytes));
        print_list("cpu_seconds", seconds);
    }
    bool same = true;
    if (device == "both") {
        same = gpu.finish == cpu.finish && gpu.host_finish == cpu.host_finish;
        std::printf(",\"gpu_equals_cpu\":%s", same ? "true" : "false");
    }
    std::printf("}\n");
    const auto& result = device == "cpu" ? cpu : gpu;
    if (options.contains("csv")) {
        std::ofstream csv(options["csv"]);
        csv << "L,o,g,G,O,finish";
        if (hosts) for (std::uint32_t host = 0; host < program.hosts; ++host) csv << ",host" << host;
        csv << '\n';
        for (std::size_t k = 0; k < settings.size(); ++k) {
            csv << settings.L[k] << ',' << settings.o[k] << ',' << settings.g[k] << ',' << settings.G[k] << ','
                << settings.O[k] << ',' << result.finish[k];
            if (hosts) for (std::uint32_t host = 0; host < program.hosts; ++host)
                csv << ',' << result.host_finish[host * settings.size() + k];
            csv << '\n';
        }
        if (!csv.flush()) throw std::runtime_error("cannot write " + options["csv"]);
    }
    return same ? 0 : 1;
}

} // namespace

int main(int argc, char** argv) {
    try {
        return run(argc, argv);
    } catch (const std::exception& error) {
        std::cerr << "latency_sweep: " << error.what() << '\n';
        return 2;
    }
}
