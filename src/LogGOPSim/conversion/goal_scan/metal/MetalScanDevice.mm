// The scan device on Metal. The GPU shares memory with the host, so the kernels work on the host
// arrays in place. They are compiled when the device is created, from ScanKernels.h and
// ScanKernels.metal, which the build embeds; so the build needs no Metal compiler.
#include "conversion/goal_scan/ScanDevice.hpp"
#include "MetalScanKernelSource.hpp"

#import <Foundation/Foundation.h>
#import <Metal/Metal.h>

#include <algorithm>
#include <cstring>
#include <stdexcept>

namespace traceschema::goal_scan {
namespace {

std::string describe(NSError* error) {
    return error ? std::string(error.localizedDescription.UTF8String) : "unknown error";
}

class MetalScanDevice final : public ScanDevice {
public:
    MetalScanDevice() {
        device_ = MTLCreateSystemDefaultDevice();
        if (!device_) throw std::runtime_error("no Metal GPU");
        queue_ = [device_ newCommandQueue];
        NSError* error = nil;
        library_ = [device_ newLibraryWithSource:@(metal_scan_kernel_source) options:[MTLCompileOptions new]
                                           error:&error];
        if (!library_) throw std::runtime_error("cannot compile the GPU kernels: " + describe(error));
    }

    void load(HostArray text, const std::string& custom_names, const std::vector<std::uint32_t>& ranges) override {
        text_ = wrap(text);
        custom_names_ = copy(custom_names.data(), custom_names.size());
        custom_ranges_ = copy(ranges.data(), ranges.size() * sizeof(std::uint32_t));
    }

    void count_line_ends(const ScanParameters& parameters, HostArray counts) override {
        run([&](auto add) { add(@"count_line_ends", parameters.chunk_count, {text_, wrap(counts), copy(parameters)}); });
    }

    void classify_lines(const ScanParameters& parameters, HostArray first_lines, HostArray line_ends,
                        HostArray kinds) override {
        line_ends_ = wrap(line_ends);
        run([&](auto add) {
            add(@"find_line_ends", parameters.chunk_count, {text_, wrap(first_lines), line_ends_, copy(parameters)});
            add(@"classify_lines", parameters.line_count, {text_, line_ends_, wrap(kinds), copy(parameters)});
        });
    }

    std::uint32_t read_operations(const ScanParameters& parameters, const OperationStep& step) override {
        const std::uint32_t no_failure = SCAN_NO_FAILURE;
        id<MTLBuffer> failed_line = copy(&no_failure, sizeof no_failure);
        id<MTLBuffer> label_lengths = [device_ newBufferWithLength:std::max<std::size_t>(4 * parameters.operation_count, 4)
                                                           options:MTLResourceStorageModeShared];
        id<MTLBuffer> table = [device_ newBufferWithLength:(std::size_t{parameters.table_mask} + 1) * 4
                                                   options:MTLResourceStorageModeShared];
        if (!label_lengths || !table) throw std::runtime_error("cannot allocate GPU memory");
        std::memset(table.contents, 0, table.length);
        const std::vector<id<MTLBuffer>> operation_arrays{
            text_, line_ends_, wrap(step.operation_lines), wrap(step.operation_ranks), label_lengths, table,
            failed_line, copy(parameters)};
        const auto with = [&](std::vector<id<MTLBuffer>> more) {
            more.insert(more.begin(), operation_arrays.begin(), operation_arrays.end());
            return more;
        };
        run([&](auto add) {
            add(@"read_operations", parameters.operation_count,
                with({custom_names_, custom_ranges_, wrap(step.types), wrap(step.cpus), wrap(step.nics),
                      wrap(step.peers), wrap(step.tags), wrap(step.sizes), wrap(step.custom_values)}));
            add(@"insert_labels", parameters.operation_count, with({}));
            add(@"resolve_dependencies", parameters.dependency_count,
                with({wrap(step.dependency_lines), wrap(step.dependency_ranks), wrap(step.rank_first_operations),
                      wrap(step.dependents), wrap(step.prerequisites), wrap(step.start_dependencies)}));
        });
        return *static_cast<const std::uint32_t*>(failed_line.contents);
    }

private:
    id<MTLDevice> device_;
    id<MTLCommandQueue> queue_;
    id<MTLLibrary> library_;
    NSMutableDictionary<NSString*, id<MTLComputePipelineState>>* pipelines_ = [NSMutableDictionary new];
    id<MTLBuffer> text_, custom_names_, custom_ranges_, line_ends_;

    // A buffer over a host array, without a copy.
    id<MTLBuffer> wrap(HostArray array) {
        if (array.capacity_bytes > device_.maxBufferLength)
            throw std::runtime_error("the input is too large for one GPU buffer");
        id<MTLBuffer> buffer = [device_ newBufferWithBytesNoCopy:array.data length:array.capacity_bytes
                                                         options:MTLResourceStorageModeShared deallocator:nil];
        if (!buffer) throw std::runtime_error("cannot share memory with the GPU");
        return buffer;
    }

    id<MTLBuffer> copy(const void* memory, std::size_t bytes) {
        static constexpr std::uint64_t placeholder = 0; // Metal has no empty buffers.
        id<MTLBuffer> buffer = [device_ newBufferWithBytes:bytes ? memory : &placeholder
                                                    length:bytes ? bytes : sizeof placeholder
                                                   options:MTLResourceStorageModeShared];
        if (!buffer) throw std::runtime_error("cannot allocate GPU memory");
        return buffer;
    }
    id<MTLBuffer> copy(const ScanParameters& parameters) { return copy(&parameters, sizeof parameters); }

    // Runs the kernels that add_kernels adds with add(name, threads, buffers), in order, and
    // waits for them.
    template<class AddKernels>
    void run(AddKernels add_kernels) {
        @autoreleasepool {
            id<MTLCommandBuffer> commands = [queue_ commandBuffer];
            id<MTLComputeCommandEncoder> encoder = [commands computeCommandEncoder];
            add_kernels([&](NSString* name, std::size_t threads, const std::vector<id<MTLBuffer>>& buffers) {
                if (threads == 0) return;
                id<MTLComputePipelineState> pipeline = get_pipeline(name);
                [encoder setComputePipelineState:pipeline];
                NSUInteger index = 0;
                for (id<MTLBuffer> buffer : buffers) [encoder setBuffer:buffer offset:0 atIndex:index++];
                const auto group = std::min<NSUInteger>(pipeline.maxTotalThreadsPerThreadgroup, 256);
                [encoder dispatchThreads:MTLSizeMake(threads, 1, 1) threadsPerThreadgroup:MTLSizeMake(group, 1, 1)];
            });
            [encoder endEncoding];
            [commands commit];
            [commands waitUntilCompleted];
            if (commands.status != MTLCommandBufferStatusCompleted)
                throw std::runtime_error("the GPU failed: " + describe(commands.error));
        }
    }

    id<MTLComputePipelineState> get_pipeline(NSString* name) {
        if (id<MTLComputePipelineState> pipeline = pipelines_[name]) return pipeline;
        NSError* error = nil;
        id<MTLFunction> function = [library_ newFunctionWithName:name];
        id<MTLComputePipelineState> pipeline =
            function ? [device_ newComputePipelineStateWithFunction:function error:&error] : nil;
        if (!pipeline) throw std::runtime_error("cannot prepare a GPU kernel: " + describe(error));
        pipelines_[name] = pipeline;
        return pipeline;
    }
};

} // namespace

std::unique_ptr<ScanDevice> create_gpu_scan_device() {
    @autoreleasepool {
        return std::make_unique<MetalScanDevice>();
    }
}

} // namespace traceschema::goal_scan
