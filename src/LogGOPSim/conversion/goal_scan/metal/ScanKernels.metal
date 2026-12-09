// The Metal kernels of the GPU scan: each hands its buffers to the scan_* function of the same
// name in ScanKernels.h, which the build puts in front of this file (MetalScanDevice.mm compiles
// both at run time). Buffers 0..7 of the operation kernels are the same for all three.

#define SCAN_OPERATION_ARRAYS                                                                          \
    device const scan_u8 *text [[buffer(0)]], device const scan_u64 *line_ends [[buffer(1)]],          \
        device const scan_u32 *operation_lines [[buffer(2)]],                                          \
        device const scan_u32 *operation_ranks [[buffer(3)]], device scan_u32 *label_lengths [[buffer(4)]], \
        device atomic_uint *table [[buffer(5)]], device atomic_uint *failed_line [[buffer(6)]],        \
        constant ScanParameters &parameters [[buffer(7)]]

static ScanOperationArrays operation_arrays(device const scan_u8* text, device const scan_u64* line_ends,
                                            device const scan_u32* operation_lines,
                                            device const scan_u32* operation_ranks, device scan_u32* label_lengths,
                                            device atomic_uint* table, device atomic_uint* failed_line) {
    return ScanOperationArrays{text, line_ends, operation_lines, operation_ranks, label_lengths, table, failed_line};
}

#define SCAN_OPERATION_ARRAY_ARGUMENTS \
    operation_arrays(text, line_ends, operation_lines, operation_ranks, label_lengths, table, failed_line)

kernel void count_line_ends(device const scan_u8* text [[buffer(0)]], device scan_u32* counts [[buffer(1)]],
                            constant ScanParameters& parameters [[buffer(2)]], uint chunk [[thread_position_in_grid]]) {
    scan_count_line_ends(chunk, text, counts, parameters);
}

kernel void find_line_ends(device const scan_u8* text [[buffer(0)]], device const scan_u32* first_lines [[buffer(1)]],
                           device scan_u64* line_ends [[buffer(2)]], constant ScanParameters& parameters [[buffer(3)]],
                           uint chunk [[thread_position_in_grid]]) {
    scan_find_line_ends(chunk, text, first_lines, line_ends, parameters);
}

kernel void classify_lines(device const scan_u8* text [[buffer(0)]], device const scan_u64* line_ends [[buffer(1)]],
                           device scan_u8* kinds [[buffer(2)]], constant ScanParameters& parameters [[buffer(3)]],
                           uint line [[thread_position_in_grid]]) {
    scan_classify_line(line, text, line_ends, kinds, parameters);
}

kernel void read_operations(SCAN_OPERATION_ARRAYS, constant scan_u8* custom_names [[buffer(8)]],
                            constant scan_u32* custom_ranges [[buffer(9)]], device scan_u8* types [[buffer(10)]],
                            device scan_u8* cpus [[buffer(11)]], device scan_u8* nics [[buffer(12)]],
                            device scan_u32* peers [[buffer(13)]], device scan_u32* tags [[buffer(14)]],
                            device scan_u64* sizes [[buffer(15)]], device scan_u64* custom [[buffer(16)]],
                            uint operation [[thread_position_in_grid]]) {
    scan_read_operation_line(operation, SCAN_OPERATION_ARRAY_ARGUMENTS,
                             ScanOperationColumns{types, cpus, nics, peers, tags, sizes, custom}, parameters,
                             ScanCustomFields{custom_names, custom_ranges});
}

kernel void insert_labels(SCAN_OPERATION_ARRAYS, uint operation [[thread_position_in_grid]]) {
    scan_insert_label(operation, SCAN_OPERATION_ARRAY_ARGUMENTS, parameters);
}

kernel void resolve_dependencies(SCAN_OPERATION_ARRAYS, device const scan_u32* dependency_lines [[buffer(8)]],
                                 device const scan_u32* dependency_ranks [[buffer(9)]],
                                 device const scan_u32* rank_first_operations [[buffer(10)]],
                                 device scan_u32* dependents [[buffer(11)]], device scan_u32* prerequisites [[buffer(12)]],
                                 device scan_u8* start_dependencies [[buffer(13)]],
                                 uint dependency [[thread_position_in_grid]]) {
    scan_resolve_dependency(dependency, SCAN_OPERATION_ARRAY_ARGUMENTS,
                            ScanDependencyArrays{dependency_lines, dependency_ranks, rank_first_operations, dependents,
                                                 prerequisites, start_dependencies},
                            parameters);
}
