// The replay on a GPU: one warp runs the instructions of one host for 32 settings. All 32 threads
// execute the same instruction at the same time, the host's clocks stay in the threads' registers,
// and only messages go through memory. No barriers or levels: a warp that needs a message waits for
// its slot to fill, as sync-free sparse triangular solvers do (Liu et al., Euro-Par 2016).
//
// Nothing guarantees that the sender's warp is on the GPU at the same time, for instance with more
// hosts than warps. So a warp that has waited too long saves its clocks and its position and
// leaves, which makes room for others, and the host starts the kernel again until every warp is
// through. The earliest instruction in recorded order never waits, so every launch makes progress.
#include "Program.hpp"

#include <algorithm>
#include <chrono>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#include <cuda_runtime.h>

namespace latency_sweep {
namespace {

using Time = unsigned long long;
constexpr unsigned lanes = 32;

void check(cudaError_t status, const char* what) {
    if (status != cudaSuccess)
        throw std::runtime_error(std::string("the GPU failed to ") + what + ": " + cudaGetErrorString(status));
}

template<class T>
class DeviceArray {
public:
    DeviceArray() = default;
    explicit DeviceArray(std::size_t count) : count_(count) {
        check(cudaMalloc(&data_, std::max<std::size_t>(count, 1) * sizeof(T)), "allocate memory");
    }
    DeviceArray(const T* host, std::size_t count) : DeviceArray(count) { copy_from(host, count); }
    ~DeviceArray() { if (data_) cudaFree(data_); }
    DeviceArray(DeviceArray&& other) noexcept : data_(std::exchange(other.data_, nullptr)), count_(other.count_) {}
    DeviceArray& operator=(DeviceArray&& other) noexcept {
        std::swap(data_, other.data_);
        std::swap(count_, other.count_);
        return *this;
    }
    void copy_from(const T* host, std::size_t count) {
        if (count) check(cudaMemcpy(data_, host, count * sizeof(T), cudaMemcpyHostToDevice), "copy to the GPU");
    }
    void copy_to(T* host, std::size_t count) const {
        if (count) check(cudaMemcpy(host, data_, count * sizeof(T), cudaMemcpyDeviceToHost), "copy from the GPU");
    }
    void fill(int byte) { check(cudaMemset(data_, byte, count_ * sizeof(T)), "clear memory"); }
    T* get() const { return static_cast<T*>(data_); }

private:
    void* data_ = nullptr;
    std::size_t count_ = 0;
};

struct Arguments {
    const Instruction* instructions;
    const std::uint64_t* first_instructions;
    const std::uint32_t *L, *o, *g, *G, *O; // By setting of this pass.
    Time* slots;             // [slot * settings + setting]
    Time* clocks;            // [(host * clocks_per_host + clock) * settings + setting]
    std::uint32_t* positions; // [group * hosts + host]: instructions done.
    std::uint32_t* finished;  // Warps through with their host.
    std::uint32_t settings;   // A multiple of lanes.
    std::uint32_t hosts, cpus, nics;
    std::uint32_t wait_cycles, run_cycles; // How long a warp waits for one slot, and runs, before it leaves.
};

// (size - 1) * x modulo 2^64, as LogGOPSim computes it, also for size 0.
__device__ Time times(std::uint32_t size, std::uint32_t x) { return static_cast<Time>(size) * x - x; }

// A host's clocks in the thread's registers where every host has one CPU and one NIC, else in a
// small array in its own memory.
template<unsigned Cpus, unsigned Nics>
struct Clocks {
    Time no_[Cpus], gs_[Nics], gr_[Nics];
    __device__ Time& no(unsigned cpu) { return no_[cpu]; }
    __device__ Time& gs(unsigned nic) { return gs_[nic]; }
    __device__ Time& gr(unsigned nic) { return gr_[nic]; }
};
template<>
struct Clocks<1, 1> {
    Time no_, gs_, gr_;
    __device__ Time& no(unsigned) { return no_; }
    __device__ Time& gs(unsigned) { return gs_; }
    __device__ Time& gr(unsigned) { return gr_; }
};

template<unsigned Cpus, unsigned Nics>
__global__ void replay(Arguments a) {
    const unsigned host = blockIdx.x % a.hosts, group = blockIdx.x / a.hosts;
    const unsigned setting = group * lanes + threadIdx.x;
    const std::uint32_t count = static_cast<std::uint32_t>(a.first_instructions[host + 1] - a.first_instructions[host]);
    std::uint32_t position = a.positions[blockIdx.x];
    if (position > count) return; // Through in an earlier launch.
    const Instruction* const instructions = a.instructions + a.first_instructions[host];
    const Time L = a.L[setting], o = a.o[setting];
    const std::uint32_t g = a.g[setting], G = a.G[setting], O = a.O[setting];
    const unsigned clocks_per_host = a.cpus + 2 * a.nics;
    Time* const saved = a.clocks + static_cast<std::size_t>(host) * clocks_per_host * a.settings + setting;
    Clocks<Cpus, Nics> clocks;
    for (unsigned cpu = 0; cpu < a.cpus; ++cpu) clocks.no(cpu) = saved[static_cast<std::size_t>(cpu) * a.settings];
    for (unsigned nic = 0; nic < a.nics; ++nic) {
        clocks.gs(nic) = saved[static_cast<std::size_t>(a.cpus + 2 * nic) * a.settings];
        clocks.gr(nic) = saved[static_cast<std::size_t>(a.cpus + 2 * nic + 1) * a.settings];
    }

    const unsigned start = static_cast<unsigned>(clock());
    bool leave = false;
    // The next instruction is loaded while this one is computed: a load only costs time once its
    // result is used.
    Instruction next = instructions[position < count ? position : 0];
    for (; position < count; ++position) {
        const Instruction instruction = next;
        if (position + 1 < count) next = instructions[position + 1];
        volatile Time* const in = a.slots + static_cast<std::size_t>(instruction.in) * a.settings + setting;
        volatile Time* const out = a.slots + static_cast<std::size_t>(instruction.out) * a.settings + setting;
        // Wait until the value to read is there and the value to overwrite has been read. All threads
        // look at their own value each time: letting one look for all costs a second trip to memory.
        Time value = 0;
        const bool reads = instruction.in != no_slot, waits = instruction.out_use != 0;
        const Time full = static_cast<Time>(2 * instruction.out_use + 1) << time_bits;
        if (reads || waits) {
            unsigned since = 0;
            for (bool first = true;; first = false) {
                bool ready = true;
                if (reads) {
                    value = *in;
                    ready = value >> time_bits == 2u * instruction.in_use + 1;
                }
                if (waits) ready = ready && *out == static_cast<Time>(2 * instruction.out_use) << time_bits;
                if (__all_sync(0xFFFFFFFFu, ready)) break;
                const unsigned now = static_cast<unsigned>(clock());
                if (first) since = now;
                else if (__any_sync(0xFFFFFFFFu, now - since > a.wait_cycles)) {
                    leave = true;
                    break;
                }
            }
            if (leave) break;
            value &= time_mask;
            if (instruction.frees_in) *in = static_cast<Time>(2 * instruction.in_use + 2) << time_bits;
        }
        Time& no = clocks.no(instruction.cpu);
        no += instruction.calculation;
        switch (instruction.operation) {
        case Send: {
            Time& gs = clocks.gs(instruction.nic);
            const Time t = max(no, gs);
            no = t + o + times(instruction.size, O);
            gs = t + g + times(instruction.size, G);
            *out = full | t;
            break;
        }
        case Message: {
            Time& gr = clocks.gr(instruction.nic);
            const Time t = max(max(no, gr), value + o + L);
            const Time bytes = times(instruction.size, G);
            no = t + o + max(times(instruction.size, O), bytes);
            gr = t + g + bytes;
            if (instruction.out != no_slot) *out = full | t;
            break;
        }
        case Post: *out = full | no; break;
        case Release: {
            Time& gs = clocks.gs(instruction.nic);
            no = max(no, value);
            gs = max(gs, value);
            break;
        }
        default: break;
        }
        if ((position & 255) == 255 &&
            __any_sync(0xFFFFFFFFu, static_cast<unsigned>(clock()) - start > a.run_cycles)) {
            ++position;
            break;
        }
    }
    for (unsigned cpu = 0; cpu < a.cpus; ++cpu) saved[static_cast<std::size_t>(cpu) * a.settings] = clocks.no(cpu);
    for (unsigned nic = 0; nic < a.nics; ++nic) {
        saved[static_cast<std::size_t>(a.cpus + 2 * nic) * a.settings] = clocks.gs(nic);
        saved[static_cast<std::size_t>(a.cpus + 2 * nic + 1) * a.settings] = clocks.gr(nic);
    }
    if (threadIdx.x == 0) {
        const bool through = position == count;
        a.positions[blockIdx.x] = through ? count + 1 : position;
        if (through) atomicAdd(a.finished, 1u);
    }
}

// The latest clock of any CPU, by setting.
__global__ void find_finish(const Time* clocks, Time* finish, std::uint32_t settings, std::uint32_t hosts,
                            std::uint32_t cpus, std::uint32_t clocks_per_host) {
    const unsigned setting = blockIdx.x * blockDim.x + threadIdx.x;
    if (setting >= settings) return;
    Time last = 0;
    for (unsigned host = 0; host < hosts; ++host)
        for (unsigned cpu = 0; cpu < cpus; ++cpu)
            last = max(last, clocks[(static_cast<std::size_t>(host) * clocks_per_host + cpu) * settings + setting]);
    finish[setting] = last;
}

void launch(const Arguments& arguments, unsigned blocks) {
    if (arguments.cpus == 1 && arguments.nics == 1) replay<1, 1><<<blocks, lanes>>>(arguments);
    else if (arguments.cpus <= 8 && arguments.nics <= 2) replay<8, 2><<<blocks, lanes>>>(arguments);
    else if (arguments.cpus <= 32 && arguments.nics <= 8) replay<32, 8><<<blocks, lanes>>>(arguments);
    else replay<256, 256><<<blocks, lanes>>>(arguments);
    check(cudaGetLastError(), "start the replay");
}

cudaDeviceProp get_properties() {
    cudaDeviceProp properties{};
    check(cudaGetDeviceProperties(&properties, 0), "describe itself");
    return properties;
}

// In cycles per second. CUDA 13.5 no longer has cudaDeviceProp::clockRate; 12.9 and 13.5 have the attribute.
double get_clock_rate() {
    int kilohertz = 0;
    check(cudaDeviceGetAttribute(&kilohertz, cudaDevAttrClockRate, 0), "report its clock rate");
    return kilohertz * 1e3;
}

} // namespace

std::string describe_gpu() {
    int devices = 0;
    if (cudaGetDeviceCount(&devices) != cudaSuccess || devices == 0) return "";
    return get_properties().name;
}

Result replay_on_gpu(const Program& recorded, const Settings& settings, const GpuOptions& options) {
    const auto properties = get_properties();
    check(cudaFree(nullptr), "start"); // The CUDA context, which is not part of the replay's time.
    Result result;
    const auto now = [] { return std::chrono::steady_clock::now(); };
    const auto seconds_since = [&](auto start) { return std::chrono::duration<double>(now() - start).count(); };

    const std::size_t hosts = recorded.hosts, clocks_per_host = recorded.cpus + std::size_t{2} * recorded.nics;
    std::size_t free_bytes = 0, total_bytes = 0;
    check(cudaMemGetInfo(&free_bytes, &total_bytes), "report its memory");
    const std::uint64_t budget = options.memory_bytes ? options.memory_bytes : free_bytes / 100 * 85;
    const std::uint64_t program_bytes = recorded.instructions.size() * sizeof(Instruction) + (hosts + 1) * 8;
    if (program_bytes >= budget) throw std::runtime_error("the program does not fit in the GPU's memory");

    // Settings per pass: as many as the GPU has warps for with every host on it at once, in groups
    // of 32, but at least one group. More hosts than warps take turns.
    const std::size_t warps = std::size_t(properties.multiProcessorCount) *
                              std::min(32, properties.maxThreadsPerMultiProcessor / int(lanes));
    std::size_t groups = std::max<std::size_t>(warps / hosts, 1);
    if (options.settings_per_pass) groups = (options.settings_per_pass + lanes - 1) / lanes;
    groups = std::min(groups, (settings.size() + lanes - 1) / lanes);

    // Slots: few, so that they stay in the GPU's cache; twice what the recorded order needs was close
    // to the fastest on an RTX 2080, all values in slots of their own 1.4 to 2 times slower. Where
    // hosts take turns on the GPU, more slots let each run further ahead before it must wait.
    std::uint64_t values = 0;
    for (const auto& instruction : recorded.instructions) values += instruction.out != no_slot;
    Program program = recorded;
    assign_slots(program, 0);
    const std::uint64_t fewest = program.slots; // What the recorded order needs.
    const std::uint64_t enough = options.slots ? std::min(options.slots, values) : std::min<std::uint64_t>(
        values, std::max<std::uint64_t>({(hosts <= warps ? 2 : 16) * fewest, 512, values / (most_uses / 2)}));
    const auto slots_for = [&](std::size_t pass) -> std::uint64_t {
        const std::uint64_t per_value = pass * lanes * sizeof(Time), clocks = hosts * clocks_per_host * per_value;
        const std::uint64_t left = budget - program_bytes;
        return left <= clocks ? 0 : (left - clocks) / per_value;
    };
    while (groups > 1 && slots_for(groups) < enough) --groups;
    const std::uint64_t slots = std::min<std::uint64_t>({slots_for(groups), enough, no_slot - 1});
    if (slots < std::max<std::uint64_t>(fewest, 1) && values) throw std::runtime_error("too little GPU memory for the messages in flight");
    program = recorded;
    assign_slots(program, static_cast<std::uint32_t>(std::max<std::uint64_t>(slots, 1)));
    order_by_host(program);

    const std::size_t per_pass = groups * lanes;
    const auto upload_start = now();
    const DeviceArray<Instruction> instructions(program.instructions.data(), program.instructions.size());
    const DeviceArray<std::uint64_t> first_instructions(program.first_instructions.data(), hosts + 1);
    check(cudaDeviceSynchronize(), "copy the program");
    result.upload_seconds = seconds_since(upload_start);

    const auto start = now();
    DeviceArray<Time> device_slots(std::size_t{program.slots} * per_pass), clocks(hosts * clocks_per_host * per_pass),
        finish(per_pass);
    DeviceArray<std::uint32_t> positions(groups * hosts), finished(1), parameters(5 * per_pass);
    result.finish.resize(settings.size());
    if (options.with_hosts) result.host_finish.resize(settings.size() * hosts);
    for (std::size_t first = 0; first < settings.size(); first += per_pass) {
        const std::size_t count = std::min(per_pass, settings.size() - first);
        const std::size_t used_groups = (count + lanes - 1) / lanes;
        // The last group is filled up with copies of the last setting.
        std::vector<std::uint32_t> values_of(5 * per_pass);
        const std::vector<std::uint32_t>* const fields[] = {&settings.L, &settings.o, &settings.g, &settings.G, &settings.O};
        for (std::size_t field = 0; field < 5; ++field)
            for (std::size_t k = 0; k < per_pass; ++k)
                values_of[field * per_pass + k] = (*fields[field])[first + std::min(k, count - 1)];
        parameters.copy_from(values_of.data(), values_of.size());
        device_slots.fill(0); // Every slot's first use is empty.
        clocks.fill(0);
        positions.fill(0);
        finished.fill(0);
        const auto* const p = parameters.get();
        const std::size_t blocks = used_groups * hosts;
        // A launch lasts at most about half a second, as a GPU that also drives a display may stop
        // a kernel after two: warps beyond the GPU's room run after the first ones.
        const double waves = std::max(1.0, double(blocks) / double(warps));
        const double cycles = get_clock_rate();
        const auto run_cycles = static_cast<std::uint32_t>(std::min(4e9, 0.5 * cycles / waves));
        const auto wait_cycles = static_cast<std::uint32_t>(std::min<double>(run_cycles, blocks <= warps ? 2e-3 * cycles : 50e-6 * cycles));
        const Arguments arguments{instructions.get(), first_instructions.get(), p, p + per_pass, p + 2 * per_pass,
                                  p + 3 * per_pass, p + 4 * per_pass, device_slots.get(), clocks.get(), positions.get(),
                                  finished.get(), static_cast<std::uint32_t>(per_pass), recorded.hosts, recorded.cpus,
                                  recorded.nics, wait_cycles, run_cycles};
        // Every launch runs at least one more instruction (see the top). One that runs none has found a
        // wrong value in a slot, which would keep this loop going forever: a bug, or a faulty GPU.
        std::vector<std::uint32_t> before(blocks, 0), after(blocks);
        for (std::uint32_t done = 0; done < blocks;) {
            launch(arguments, static_cast<unsigned>(blocks));
            ++result.launches;
            finished.copy_to(&done, 1);
            positions.copy_to(after.data(), blocks);
            if (done < blocks && after == before) {
                const std::size_t block = std::find_if(after.begin(), after.end(), [&](const auto& position) {
                    const std::size_t host = (&position - after.data()) % hosts;
                    return position <= program.first_instructions[host + 1] - program.first_instructions[host];
                }) - after.begin();
                throw std::runtime_error("the GPU replay is stuck: " + std::to_string(blocks - done) + " of " + std::to_string(blocks) +
                                         " warps wait for values that never come, the first for host " + std::to_string(block % hosts) +
                                         " at its instruction " + std::to_string(after[block]));
            }
            std::swap(before, after);
        }
        find_finish<<<static_cast<unsigned>((per_pass + 255) / 256), 256>>>(
            clocks.get(), finish.get(), static_cast<std::uint32_t>(per_pass), recorded.hosts, recorded.cpus,
            static_cast<std::uint32_t>(clocks_per_host));
        check(cudaGetLastError(), "find the last clock");
        finish.copy_to(reinterpret_cast<Time*>(result.finish.data() + first), count);
        for (std::size_t k = first; k < first + count; ++k)
            if (result.finish[k] > time_mask) throw std::runtime_error("a setting takes more than 52 simulated days");
        if (options.with_hosts) {
            std::vector<Time> all(hosts * clocks_per_host * per_pass);
            clocks.copy_to(all.data(), all.size());
            for (std::size_t host = 0; host < hosts; ++host)
                for (std::size_t cpu = 0; cpu < recorded.cpus; ++cpu)
                    for (std::size_t k = 0; k < count; ++k) {
                        auto& last = result.host_finish[host * settings.size() + first + k];
                        last = std::max<std::uint64_t>(last, all[(host * clocks_per_host + cpu) * per_pass + k]);
                    }
        }
        ++result.passes;
    }
    result.seconds = seconds_since(start);
    result.slots = program.slots;
    result.bytes = (program.slots + hosts * clocks_per_host) * per_pass * sizeof(Time);
    return result;
}

} // namespace latency_sweep
