// The scan of a GOAL text, in code that Metal, CUDA and the host compile alike: the parameters
// and constants for all of them, and the kernels' work. Each device (metal/ScanKernels.metal,
// cuda/CudaScanDevice.cu, cpu/CpuScanDevice.cpp) only hands its arguments to the scan_* functions
// here; one thread handles one chunk of text, one line, one operation or one dependency. The host
// compiles the kernels only where SCAN_KERNELS_ON_CPU is defined (the CPU device).
//
// The parsing mirrors the scanner in GoalReader.re for the lines it accepts. Any other line, and
// any input the scanner would reject, is reported as a failure; the CPU parser then reads the
// input instead, and reports the error if there is one.
#ifndef LOGGOPSIM_SCANKERNELS_H
#define LOGGOPSIM_SCANKERNELS_H

#if defined(__METAL_VERSION__)
#include <metal_stdlib>
using namespace metal;
typedef uchar scan_u8;
typedef uint scan_u32;
typedef ulong scan_u64;
#else
#include <stdint.h>
typedef uint8_t scan_u8;
typedef uint32_t scan_u32;
typedef uint64_t scan_u64;
#endif

// What a line holds; see ScannedLineKind.
#define SCAN_KIND_BLANK 0
#define SCAN_KIND_NUM_RANKS 1
#define SCAN_KIND_RANK 2
#define SCAN_KIND_CLOSE 3
#define SCAN_KIND_OPERATION 4
#define SCAN_KIND_DEPENDENCY 5
#define SCAN_KIND_UNSUPPORTED 6
// Operation types, as in OperationType.
#define SCAN_TYPE_SEND 1
#define SCAN_TYPE_RECEIVE 2
#define SCAN_TYPE_CALCULATION 3
// The peer and tag of a wildcard, as Node::any_source and Node::any_tag.
#define SCAN_ANY 0xFFFFFFFFu
// The failed line when no line failed.
#define SCAN_NO_FAILURE 0xFFFFFFFFu
// Attributes are tracked in a 64-bit mask, three bits of which are cpu, nic and tag.
#define SCAN_MAX_CUSTOM_FIELDS 61

struct ScanParameters {
    scan_u64 text_size;
    scan_u64 chunk_size; // Bytes of text one thread searches for line ends.
    scan_u32 chunk_count;
    scan_u32 line_count;
    scan_u32 operation_count;
    scan_u32 dependency_count;
    scan_u32 num_ranks; // 0 until the lines are classified.
    scan_u32 custom_count;
    scan_u32 custom_signed_mask_low; // Bit k: custom field k is signed (fields 0..31).
    scan_u32 custom_signed_mask_high; // Fields 32..63.
    scan_u32 table_mask; // The label table has table_mask + 1 slots, a power of two.
};

#if defined(__METAL_VERSION__) || defined(__CUDACC__) || defined(SCAN_KERNELS_ON_CPU)

// Address spaces: global memory, read-only data, a thread's own; functions; atomics.
#if defined(__METAL_VERSION__)
#define SCAN_GLOBAL device
#define SCAN_CONSTANT constant
#define SCAN_PRIVATE thread
#define SCAN_FUNCTION static inline
#define SCAN_ATOMIC_U32 atomic_uint

SCAN_FUNCTION void scan_atomic_min(device atomic_uint* value, scan_u32 operand) {
    atomic_fetch_min_explicit(value, operand, memory_order_relaxed);
}

// Stores desired if value is expected; returns the value before, like CUDA's atomicCAS.
SCAN_FUNCTION scan_u32 scan_atomic_cas(device atomic_uint* value, scan_u32 expected, scan_u32 desired) {
    for (;;) {
        scan_u32 found = expected;
        if (atomic_compare_exchange_weak_explicit(value, &found, desired, memory_order_relaxed, memory_order_relaxed))
            return expected;
        if (found != expected) return found; // Otherwise the weak exchange failed spuriously.
    }
}

SCAN_FUNCTION scan_u32 scan_count_bits(scan_u64 bits) { return (scan_u32)popcount(bits); }
// The index of the lowest set bit; bits must not be 0.
SCAN_FUNCTION scan_u32 scan_lowest_bit(scan_u64 bits) { return (scan_u32)ctz(bits); }
#elif defined(__CUDACC__)
#define SCAN_GLOBAL
#define SCAN_CONSTANT
#define SCAN_PRIVATE
#define SCAN_FUNCTION static __device__ inline
#define SCAN_ATOMIC_U32 unsigned int

SCAN_FUNCTION void scan_atomic_min(unsigned int* value, scan_u32 operand) { atomicMin(value, operand); }

SCAN_FUNCTION scan_u32 scan_atomic_cas(unsigned int* value, scan_u32 expected, scan_u32 desired) {
    return atomicCAS(value, expected, desired);
}

SCAN_FUNCTION scan_u32 scan_count_bits(scan_u64 bits) { return (scan_u32)__popcll(bits); }
SCAN_FUNCTION scan_u32 scan_lowest_bit(scan_u64 bits) { return (scan_u32)(__ffsll((long long)bits) - 1); }
#else
#include <atomic>
#include <bit>
#include <string.h>
#define SCAN_GLOBAL
#define SCAN_CONSTANT
#define SCAN_PRIVATE
#define SCAN_FUNCTION static inline
#define SCAN_ATOMIC_U32 unsigned int

SCAN_FUNCTION void scan_atomic_min(unsigned int* value, scan_u32 operand) {
    std::atomic_ref<unsigned int> atomic(*value);
    for (unsigned int found = atomic.load(std::memory_order_relaxed);
         operand < found && !atomic.compare_exchange_weak(found, operand, std::memory_order_relaxed);) {}
}

SCAN_FUNCTION scan_u32 scan_atomic_cas(unsigned int* value, scan_u32 expected, scan_u32 desired) {
    std::atomic_ref<unsigned int>(*value).compare_exchange_strong(expected, desired, std::memory_order_relaxed);
    return expected; // The value before, as compare_exchange_strong stores it on failure.
}

SCAN_FUNCTION scan_u32 scan_count_bits(scan_u64 bits) { return (scan_u32)std::popcount(bits); }
SCAN_FUNCTION scan_u32 scan_lowest_bit(scan_u64 bits) { return (scan_u32)std::countr_zero(bits); }
#endif

#define SCAN_MAX_UNSIGNED ((scan_u64)0xFFFFFFFFFFFFFFFFul)
#define SCAN_MAX_SIGNED ((scan_u64)0x7FFFFFFFFFFFFFFFul)
#define SCAN_MAX_U32 ((scan_u64)0xFFFFFFFFul)
#define SCAN_MAX_RANK ((scan_u64)0x7FFFFFFFul) // Rank numbers are ints in the parser.

// --- Reading one line --------------------------------------------------------------------------

struct ScanCursor {
    SCAN_GLOBAL const scan_u8* text;
    scan_u64 position;
    scan_u64 end; // Before the line's "\n" or "\r\n".
};

// line_ends[line]: the offset of the line's '\n' (or of the end of the text).
SCAN_FUNCTION ScanCursor scan_open_line(SCAN_GLOBAL const scan_u8* text, SCAN_GLOBAL const scan_u64* line_ends,
                                        scan_u32 line) {
    ScanCursor cursor;
    cursor.text = text;
    cursor.position = line == 0 ? 0 : line_ends[line - 1] + 1;
    cursor.end = line_ends[line];
    if (cursor.end > cursor.position && text[cursor.end - 1] == '\r') --cursor.end;
    return cursor;
}

SCAN_FUNCTION bool scan_at_end(SCAN_PRIVATE const ScanCursor& cursor) { return cursor.position >= cursor.end; }
SCAN_FUNCTION scan_u8 scan_peek(SCAN_PRIVATE const ScanCursor& cursor) {
    return scan_at_end(cursor) ? 0 : cursor.text[cursor.position];
}
SCAN_FUNCTION bool scan_is_blank(scan_u8 c) { return c == ' ' || c == '\t'; }
SCAN_FUNCTION bool scan_is_letter(scan_u8 c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z'); }
SCAN_FUNCTION bool scan_is_digit(scan_u8 c) { return c >= '0' && c <= '9'; }

SCAN_FUNCTION void scan_skip_blanks(SCAN_PRIVATE ScanCursor& cursor) {
    while (scan_is_blank(scan_peek(cursor))) ++cursor.position;
}

// re2c's IDENT, [a-zA-Z][a-zA-Z0-9_]*, matched as long as possible; its length, or 0.
SCAN_FUNCTION scan_u32 scan_read_identifier(SCAN_PRIVATE ScanCursor& cursor) {
    if (!scan_is_letter(scan_peek(cursor))) return 0;
    const scan_u64 start = cursor.position;
    while (scan_is_letter(scan_peek(cursor)) || scan_is_digit(scan_peek(cursor)) || scan_peek(cursor) == '_')
        ++cursor.position;
    return (scan_u32)(cursor.position - start);
}

SCAN_FUNCTION bool scan_equal_text(SCAN_GLOBAL const scan_u8* text, scan_u64 start, scan_u32 length,
                                   SCAN_CONSTANT const scan_u8* word, scan_u32 word_length) {
    if (length != word_length) return false;
    for (scan_u32 i = 0; i < length; ++i)
        if (text[start + i] != word[i]) return false;
    return true;
}

// Consumes word if the line continues with it.
SCAN_FUNCTION bool scan_read_word(SCAN_PRIVATE ScanCursor& cursor, SCAN_CONSTANT const scan_u8* word,
                                  scan_u32 length) {
    if (cursor.end - cursor.position < length) return false;
    for (scan_u32 i = 0; i < length; ++i)
        if (cursor.text[cursor.position + i] != word[i]) return false;
    cursor.position += length;
    return true;
}

// re2c's INT, [0-9]+; false without digits or if the value exceeds 64 bits.
SCAN_FUNCTION bool scan_read_unsigned(SCAN_PRIVATE ScanCursor& cursor, SCAN_PRIVATE scan_u64& value,
                                      SCAN_PRIVATE scan_u32& digits) {
    value = 0;
    digits = 0;
    while (scan_is_digit(scan_peek(cursor))) {
        const scan_u64 digit = scan_peek(cursor) - '0';
        if (value > (SCAN_MAX_UNSIGNED - digit) / 10) return false;
        value = value * 10 + digit;
        ++cursor.position;
        ++digits;
    }
    return digits > 0;
}

SCAN_FUNCTION bool scan_read_unsigned(SCAN_PRIVATE ScanCursor& cursor, SCAN_PRIVATE scan_u64& value) {
    scan_u32 digits;
    return scan_read_unsigned(cursor, value, digits);
}

#if defined(__METAL_VERSION__)
#define SCAN_WORD(name, ...) constant scan_u8 name[] = {__VA_ARGS__};
#elif defined(__CUDACC__)
#define SCAN_WORD(name, ...) static __constant__ const scan_u8 name[] = {__VA_ARGS__};
#else
#define SCAN_WORD(name, ...) static constexpr scan_u8 name[] = {__VA_ARGS__};
#endif
SCAN_WORD(scan_word_send, 's', 'e', 'n', 'd')
SCAN_WORD(scan_word_recv, 'r', 'e', 'c', 'v')
SCAN_WORD(scan_word_calc, 'c', 'a', 'l', 'c')
SCAN_WORD(scan_word_rank, 'r', 'a', 'n', 'k')
SCAN_WORD(scan_word_num_ranks, 'n', 'u', 'm', '_', 'r', 'a', 'n', 'k', 's')
SCAN_WORD(scan_word_requires, 'r', 'e', 'q', 'u', 'i', 'r', 'e', 's')
SCAN_WORD(scan_word_irequires, 'i', 'r', 'e', 'q', 'u', 'i', 'r', 'e', 's')
SCAN_WORD(scan_word_to, 't', 'o')
SCAN_WORD(scan_word_from, 'f', 'r', 'o', 'm')
SCAN_WORD(scan_word_any, '-', '1')
SCAN_WORD(scan_word_cpu, 'c', 'p', 'u')
SCAN_WORD(scan_word_nic, 'n', 'i', 'c')
SCAN_WORD(scan_word_tag, 't', 'a', 'g')
SCAN_WORD(scan_word_comment, '/', '/')
#undef SCAN_WORD
#define SCAN_IS_WORD(cursor, start, length, word) scan_equal_text((cursor).text, start, length, word, sizeof(word))
#define SCAN_READ_WORD(cursor, word) scan_read_word(cursor, word, sizeof(word))

// After a statement: only blanks or a line comment may follow.
SCAN_FUNCTION bool scan_ends_statement(SCAN_PRIVATE ScanCursor& cursor) {
    scan_skip_blanks(cursor);
    return scan_at_end(cursor) || SCAN_READ_WORD(cursor, scan_word_comment);
}

// --- Operations --------------------------------------------------------------------------------

struct ScanOperation {
    scan_u64 size;
    scan_u32 peer;
    scan_u32 tag;
    scan_u8 type;
    scan_u8 cpu;
    scan_u8 nic;
};

// The custom field declarations: names back to back, and each one's offset and length.
struct ScanCustomFields {
    SCAN_CONSTANT const scan_u8* names;
    SCAN_CONSTANT const scan_u32* ranges; // Offset and length per field.
};

SCAN_FUNCTION int scan_find_custom_field(SCAN_PRIVATE const ScanCursor& cursor, scan_u64 start, scan_u32 length,
                                         ScanCustomFields fields, SCAN_CONSTANT const ScanParameters& parameters) {
    for (scan_u32 field = 0; field < parameters.custom_count; ++field)
        if (scan_equal_text(cursor.text, start, length, fields.names + fields.ranges[2 * field],
                            fields.ranges[2 * field + 1]))
            return (int)field;
    return -1;
}

SCAN_FUNCTION bool scan_is_signed_field(scan_u32 field, SCAN_CONSTANT const ScanParameters& parameters) {
    return field < 32 ? (parameters.custom_signed_mask_low >> field) & 1
                      : (parameters.custom_signed_mask_high >> (field - 32)) & 1;
}

// The rest of an operation after its keyword (re2c states 2/3 onwards), as process_item checks it.
// custom receives the custom values in declaration order.
SCAN_FUNCTION bool scan_read_operation(SCAN_PRIVATE ScanCursor& cursor, scan_u8 type,
                                       SCAN_CONSTANT const ScanParameters& parameters, ScanCustomFields fields,
                                       SCAN_PRIVATE ScanOperation& operation, SCAN_GLOBAL scan_u64* custom) {
    operation.size = 0;
    operation.peer = 0;
    operation.tag = 0;
    operation.type = type;
    operation.cpu = 0;
    operation.nic = 0;
    scan_skip_blanks(cursor);
    if (!scan_read_unsigned(cursor, operation.size)) return false;
    if (type != SCAN_TYPE_CALCULATION) {
        scan_skip_blanks(cursor);
        if (scan_peek(cursor) != 'b') return false;
        ++cursor.position;
        scan_skip_blanks(cursor);
        if (!(type == SCAN_TYPE_SEND ? SCAN_READ_WORD(cursor, scan_word_to) : SCAN_READ_WORD(cursor, scan_word_from)))
            return false;
        scan_skip_blanks(cursor);
        scan_u64 peer;
        if (type == SCAN_TYPE_RECEIVE && SCAN_READ_WORD(cursor, scan_word_any)) peer = SCAN_ANY;
        else if (!scan_read_unsigned(cursor, peer)) return false;
        // Only a receive may name any source; other peers must be ranks of the trace.
        if (peer == SCAN_ANY ? type == SCAN_TYPE_SEND : peer >= parameters.num_ranks)
            return false;
        operation.peer = (scan_u32)peer;
    }
    // Attributes: a name, then a SIGNED_INT. Bits 0..2: cpu, nic, tag; 3 + k: custom field k.
    scan_u64 seen = 0;
    for (;;) {
        scan_skip_blanks(cursor);
        if (scan_at_end(cursor)) break;
        const scan_u64 name = cursor.position;
        const scan_u32 name_length = scan_read_identifier(cursor);
        if (name_length == 0) return false;
        scan_skip_blanks(cursor);
        const bool negative = scan_peek(cursor) == '-';
        if (negative) ++cursor.position;
        scan_u64 magnitude;
        scan_u32 digits;
        if (!scan_read_unsigned(cursor, magnitude, digits)) return false;
        scan_u64 bit;
        if (SCAN_IS_WORD(cursor, name, name_length, scan_word_cpu) ||
            SCAN_IS_WORD(cursor, name, name_length, scan_word_nic)) {
            if (negative || magnitude > 255) return false;
            const bool cpu = SCAN_IS_WORD(cursor, name, name_length, scan_word_cpu);
            bit = cpu ? 1 : 2;
            if (cpu) operation.cpu = (scan_u8)magnitude;
            else operation.nic = (scan_u8)magnitude;
        } else if (SCAN_IS_WORD(cursor, name, name_length, scan_word_tag) && type != SCAN_TYPE_CALCULATION) {
            bit = 4;
            if (negative) {
                if (magnitude != 1 || digits != 1) return false; // Only exactly "-1" means any tag.
                operation.tag = SCAN_ANY;
            } else {
                if (magnitude > SCAN_MAX_U32) return false;
                operation.tag = (scan_u32)magnitude;
            }
        } else {
            const int field = scan_find_custom_field(cursor, name, name_length, fields, parameters);
            if (field < 0) return false;
            bit = (scan_u64)1 << (3 + field);
            scan_u64 value = magnitude;
            if (scan_is_signed_field((scan_u32)field, parameters)) {
                if (magnitude > (negative ? SCAN_MAX_SIGNED + 1 : SCAN_MAX_SIGNED)) return false;
                if (negative) value = 0 - magnitude;
            } else if (negative) {
                return false;
            }
            custom[field] = value;
        }
        if (seen & bit) return false; // Duplicate attribute.
        seen |= bit;
    }
    const scan_u64 required = (((scan_u64)1 << parameters.custom_count) - 1) << 3;
    return (seen & required) == required;
}

// --- Lines -------------------------------------------------------------------------------------

struct ScanLine {
    scan_u8 kind;
    // Operations: the label (length 0 if none). Dependencies: both labels, and irequires or not.
    scan_u64 label_start;
    scan_u32 label_length;
    scan_u64 prerequisite_start;
    scan_u32 prerequisite_length;
    bool start_dependency;
    scan_u8 operation_type; // Operations: SCAN_TYPE_*.
};

SCAN_FUNCTION scan_u8 scan_operation_type(SCAN_PRIVATE const ScanCursor& cursor, scan_u64 start, scan_u32 length) {
    if (SCAN_IS_WORD(cursor, start, length, scan_word_send)) return SCAN_TYPE_SEND;
    if (SCAN_IS_WORD(cursor, start, length, scan_word_recv)) return SCAN_TYPE_RECEIVE;
    if (SCAN_IS_WORD(cursor, start, length, scan_word_calc)) return SCAN_TYPE_CALCULATION;
    return 0;
}

// Reads one line as re2c state 0 would start it. Rank headers, num_ranks and "}" may only be
// followed by a comment on their line; the scanner allows more, which is reported unsupported.
// An operation is only recognized by its keyword, after which the cursor stops: classifying the
// lines needs no more, and scan_read_operation_line reads and checks the rest.
SCAN_FUNCTION ScanLine scan_read_line(SCAN_PRIVATE ScanCursor& cursor) {
    ScanLine line;
    line.kind = SCAN_KIND_UNSUPPORTED;
    line.operation_type = 0;
    line.label_start = 0;
    line.label_length = 0;
    line.prerequisite_start = 0;
    line.prerequisite_length = 0;
    line.start_dependency = false;
    scan_skip_blanks(cursor);
    if (scan_at_end(cursor) || SCAN_READ_WORD(cursor, scan_word_comment)) {
        line.kind = SCAN_KIND_BLANK;
        return line;
    }
    if (scan_peek(cursor) == '}') {
        ++cursor.position;
        if (scan_ends_statement(cursor)) line.kind = SCAN_KIND_CLOSE;
        return line;
    }
    const scan_u64 word = cursor.position;
    const scan_u32 word_length = scan_read_identifier(cursor);
    if (word_length == 0) return line;
    scan_u64 number;
    if (SCAN_IS_WORD(cursor, word, word_length, scan_word_rank)) {
        scan_skip_blanks(cursor);
        if (!scan_read_unsigned(cursor, number) || number > SCAN_MAX_RANK) return line;
        scan_skip_blanks(cursor);
        if (scan_peek(cursor) != '{') return line;
        ++cursor.position;
        if (scan_ends_statement(cursor)) line.kind = SCAN_KIND_RANK;
        return line;
    }
    if (SCAN_IS_WORD(cursor, word, word_length, scan_word_num_ranks)) {
        scan_skip_blanks(cursor);
        if (scan_read_unsigned(cursor, number) && number <= SCAN_MAX_U32 && scan_ends_statement(cursor))
            line.kind = SCAN_KIND_NUM_RANKS;
        return line;
    }
    scan_u8 type = scan_operation_type(cursor, word, word_length);
    if (type == 0) {
        // A label (state 1): "label: operation" or "label requires label".
        line.label_start = word;
        line.label_length = word_length;
        scan_skip_blanks(cursor);
        if (scan_peek(cursor) == ':') {
            ++cursor.position;
            scan_skip_blanks(cursor);
            // State 4 matches the keyword itself, not an identifier: "l: calc5" is valid.
            if (SCAN_READ_WORD(cursor, scan_word_send)) type = SCAN_TYPE_SEND;
            else if (SCAN_READ_WORD(cursor, scan_word_recv)) type = SCAN_TYPE_RECEIVE;
            else if (SCAN_READ_WORD(cursor, scan_word_calc)) type = SCAN_TYPE_CALCULATION;
            else return line;
        } else {
            if (SCAN_READ_WORD(cursor, scan_word_requires)) line.start_dependency = false;
            else if (SCAN_READ_WORD(cursor, scan_word_irequires)) line.start_dependency = true;
            else return line;
            scan_skip_blanks(cursor);
            line.prerequisite_start = cursor.position;
            line.prerequisite_length = scan_read_identifier(cursor);
            scan_skip_blanks(cursor);
            if (line.prerequisite_length > 0 && scan_at_end(cursor)) line.kind = SCAN_KIND_DEPENDENCY;
            return line;
        }
    }
    line.kind = SCAN_KIND_OPERATION;
    line.operation_type = type;
    return line;
}

// --- Kernels: lines ----------------------------------------------------------------------------

// Chunks are searched 8 bytes at a time: on a GPU the text starts aligned (page-aligned host
// memory or a GPU allocation), the CPU loads words at any offset, and chunk_size is a multiple of
// 8, so only the end of the last chunk is searched byte by byte. Words are little-endian on every supported processor, so byte k of the word
// at offset i is text[i + k].

// Bit 8k + 7 is set if byte k of word is '\n', and no other bit (exact, unlike the usual
// zero-byte test).
SCAN_FUNCTION scan_u64 scan_line_end_bits(scan_u64 word) {
    const scan_u64 low_bits = 0x7F7F7F7F7F7F7F7Ful;
    const scan_u64 difference = word ^ 0x0A0A0A0A0A0A0A0Aul; // Bytes that are '\n' become 0.
    // Per byte, without carries between bytes: bit 7 of (low 7 bits + 0x7F) is set if the low 7
    // bits are not 0; or-ing in the byte itself, if the byte is not 0.
    return ~(((difference & low_bits) + low_bits) | difference | low_bits);
}

SCAN_FUNCTION scan_u64 scan_chunk_end(scan_u32 chunk, SCAN_CONSTANT const ScanParameters& parameters) {
    const scan_u64 end = (scan_u64)(chunk + 1) * parameters.chunk_size;
    return end < parameters.text_size ? end : parameters.text_size;
}

SCAN_FUNCTION scan_u64 scan_load_word(SCAN_GLOBAL const scan_u8* text, scan_u64 position) {
#if defined(SCAN_KERNELS_ON_CPU)
    // A window of the scan to disk starts at any line, so the CPU loads words unaligned.
    scan_u64 word;
    memcpy(&word, text + position, sizeof word);
    return word;
#else
    return *(SCAN_GLOBAL const scan_u64*)(text + position);
#endif
}

// counts[chunk]: how many lines end in the chunk.
SCAN_FUNCTION void scan_count_line_ends(scan_u32 chunk, SCAN_GLOBAL const scan_u8* text,
                                        SCAN_GLOBAL scan_u32* counts, SCAN_CONSTANT const ScanParameters& parameters) {
    if (chunk >= parameters.chunk_count) return;
    const scan_u64 end = scan_chunk_end(chunk, parameters);
    scan_u64 i = (scan_u64)chunk * parameters.chunk_size;
    scan_u32 count = 0;
    for (; i + 8 <= end; i += 8) count += scan_count_bits(scan_line_end_bits(scan_load_word(text, i)));
    for (; i < end; ++i) count += text[i] == '\n';
    counts[chunk] = count;
}

// line_ends[line]: the offset of the line's '\n'. first_lines[chunk]: the lines ending before it.
SCAN_FUNCTION void scan_find_line_ends(scan_u32 chunk, SCAN_GLOBAL const scan_u8* text,
                                       SCAN_GLOBAL const scan_u32* first_lines, SCAN_GLOBAL scan_u64* line_ends,
                                       SCAN_CONSTANT const ScanParameters& parameters) {
    if (chunk >= parameters.chunk_count) return;
    const scan_u64 end = scan_chunk_end(chunk, parameters);
    scan_u64 i = (scan_u64)chunk * parameters.chunk_size;
    scan_u32 line = first_lines[chunk];
    for (; i + 8 <= end; i += 8)
        for (scan_u64 bits = scan_line_end_bits(scan_load_word(text, i)); bits != 0; bits &= bits - 1)
            line_ends[line++] = i + scan_lowest_bit(bits) / 8;
    for (; i < end; ++i)
        if (text[i] == '\n') line_ends[line++] = i;
}

SCAN_FUNCTION void scan_classify_line(scan_u32 line, SCAN_GLOBAL const scan_u8* text,
                                      SCAN_GLOBAL const scan_u64* line_ends, SCAN_GLOBAL scan_u8* kinds,
                                      SCAN_CONSTANT const ScanParameters& parameters) {
    if (line >= parameters.line_count) return;
    ScanCursor cursor = scan_open_line(text, line_ends, line);
    kinds[line] = scan_read_line(cursor).kind;
}

// --- Kernels: operations and dependencies ------------------------------------------------------

// What the operation and dependency kernels read and write; arrays by operation or dependency.
struct ScanOperationArrays {
    SCAN_GLOBAL const scan_u8* text;
    SCAN_GLOBAL const scan_u64* line_ends;
    SCAN_GLOBAL const scan_u32* operation_lines;
    SCAN_GLOBAL const scan_u32* operation_ranks;
    SCAN_GLOBAL scan_u32* label_lengths;
    SCAN_GLOBAL SCAN_ATOMIC_U32* table; // Operation + 1 per used slot, 0 for a free one.
    SCAN_GLOBAL SCAN_ATOMIC_U32* failed_line; // The lowest line that failed.
};

SCAN_FUNCTION void scan_fail(SCAN_GLOBAL SCAN_ATOMIC_U32* failed_line, scan_u32 line) {
    scan_atomic_min(failed_line, line);
}

// Columns: type, cpu, nic, peer, tag, size, custom values (operation-major).
struct ScanOperationColumns {
    SCAN_GLOBAL scan_u8* types;
    SCAN_GLOBAL scan_u8* cpus;
    SCAN_GLOBAL scan_u8* nics;
    SCAN_GLOBAL scan_u32* peers;
    SCAN_GLOBAL scan_u32* tags;
    SCAN_GLOBAL scan_u64* sizes;
    SCAN_GLOBAL scan_u64* custom;
};

SCAN_FUNCTION void scan_read_operation_line(scan_u32 operation, ScanOperationArrays arrays,
                                            ScanOperationColumns columns,
                                            SCAN_CONSTANT const ScanParameters& parameters, ScanCustomFields fields) {
    if (operation >= parameters.operation_count) return;
    const scan_u32 line_index = arrays.operation_lines[operation];
    ScanCursor cursor = scan_open_line(arrays.text, arrays.line_ends, line_index);
    const ScanLine line = scan_read_line(cursor);
    ScanOperation values;
    if (line.kind != SCAN_KIND_OPERATION ||
        !scan_read_operation(cursor, line.operation_type, parameters, fields, values,
                             columns.custom + (scan_u64)operation * parameters.custom_count)) {
        scan_fail(arrays.failed_line, line_index);
        return;
    }
    columns.types[operation] = values.type;
    columns.cpus[operation] = values.cpu;
    columns.nics[operation] = values.nic;
    columns.peers[operation] = values.peer;
    columns.tags[operation] = values.tag;
    columns.sizes[operation] = values.size;
    arrays.label_lengths[operation] = line.label_length;
}

// The label of an operation line starts at its first non-blank character.
SCAN_FUNCTION scan_u64 scan_label_start(ScanOperationArrays arrays, scan_u32 operation) {
    ScanCursor cursor = scan_open_line(arrays.text, arrays.line_ends, arrays.operation_lines[operation]);
    scan_skip_blanks(cursor);
    return cursor.position;
}

SCAN_FUNCTION scan_u32 scan_hash_label(SCAN_GLOBAL const scan_u8* text, scan_u64 start, scan_u32 length,
                                       scan_u32 rank) {
    scan_u32 hash = 2166136261u ^ rank * 16777619u; // FNV-1a, seeded with the rank.
    for (scan_u32 i = 0; i < length; ++i) hash = (hash ^ text[start + i]) * 16777619u;
    return hash ^ (hash >> 15);
}

// Whether the operation has this label in this rank.
SCAN_FUNCTION bool scan_has_label(ScanOperationArrays arrays, scan_u32 operation, scan_u64 start, scan_u32 length,
                                  scan_u32 rank) {
    if (arrays.operation_ranks[operation] != rank || arrays.label_lengths[operation] != length) return false;
    const scan_u64 other = scan_label_start(arrays, operation);
    for (scan_u32 i = 0; i < length; ++i)
        if (arrays.text[start + i] != arrays.text[other + i]) return false;
    return true;
}

// Enters each labelled operation into the table, keyed by rank and label; open addressing.
SCAN_FUNCTION void scan_insert_label(scan_u32 operation, ScanOperationArrays arrays,
                                     SCAN_CONSTANT const ScanParameters& parameters) {
    if (operation >= parameters.operation_count) return;
    const scan_u32 length = arrays.label_lengths[operation];
    if (length == 0) return;
    const scan_u32 line = arrays.operation_lines[operation], rank = arrays.operation_ranks[operation];
    const scan_u64 start = scan_label_start(arrays, operation);
    scan_u32 slot = scan_hash_label(arrays.text, start, length, rank) & parameters.table_mask;
    for (scan_u32 probes = 0; probes <= parameters.table_mask; ++probes) {
        const scan_u32 found = scan_atomic_cas(&arrays.table[slot], 0, operation + 1);
        if (found == 0) return;
        if (scan_has_label(arrays, found - 1, start, length, rank)) {
            // A label defined twice: the later definition is the error.
            const scan_u32 other_line = arrays.operation_lines[found - 1];
            scan_fail(arrays.failed_line, line > other_line ? line : other_line);
            return;
        }
        slot = (slot + 1) & parameters.table_mask;
    }
    scan_fail(arrays.failed_line, line);
}

// The operation with this label in rank, or -1. Runs after every label is inserted.
SCAN_FUNCTION long scan_find_label(ScanOperationArrays arrays, SCAN_CONSTANT const ScanParameters& parameters,
                                   scan_u64 start, scan_u32 length, scan_u32 rank) {
    SCAN_GLOBAL const scan_u32* table = (SCAN_GLOBAL const scan_u32*)arrays.table;
    scan_u32 slot = scan_hash_label(arrays.text, start, length, rank) & parameters.table_mask;
    for (scan_u32 probes = 0; probes <= parameters.table_mask; ++probes) {
        const scan_u32 entry = table[slot];
        if (entry == 0) return -1;
        if (scan_has_label(arrays, entry - 1, start, length, rank)) return entry - 1;
        slot = (slot + 1) & parameters.table_mask;
    }
    return -1;
}

// By dependency: the line and rank; then the rank-local node indices of both operations, and 1
// for irequires.
struct ScanDependencyArrays {
    SCAN_GLOBAL const scan_u32* lines;
    SCAN_GLOBAL const scan_u32* ranks;
    SCAN_GLOBAL const scan_u32* rank_first_operations;
    SCAN_GLOBAL scan_u32* dependents;
    SCAN_GLOBAL scan_u32* prerequisites;
    SCAN_GLOBAL scan_u8* start_dependencies;
};

SCAN_FUNCTION void scan_resolve_dependency(scan_u32 dependency, ScanOperationArrays arrays,
                                           ScanDependencyArrays dependencies,
                                           SCAN_CONSTANT const ScanParameters& parameters) {
    if (dependency >= parameters.dependency_count) return;
    const scan_u32 line_index = dependencies.lines[dependency], rank = dependencies.ranks[dependency];
    ScanCursor cursor = scan_open_line(arrays.text, arrays.line_ends, line_index);
    const ScanLine line = scan_read_line(cursor);
    const long dependent = scan_find_label(arrays, parameters, line.label_start, line.label_length, rank);
    const long prerequisite =
        scan_find_label(arrays, parameters, line.prerequisite_start, line.prerequisite_length, rank);
    // Both labels must be defined on earlier lines.
    if (line.kind != SCAN_KIND_DEPENDENCY || dependent < 0 || prerequisite < 0 ||
        arrays.operation_lines[dependent] > line_index || arrays.operation_lines[prerequisite] > line_index) {
        scan_fail(arrays.failed_line, line_index);
        return;
    }
    const scan_u32 first = dependencies.rank_first_operations[rank];
    dependencies.dependents[dependency] = (scan_u32)dependent - first;
    dependencies.prerequisites[dependency] = (scan_u32)prerequisite - first;
    dependencies.start_dependencies[dependency] = line.start_dependency ? 1 : 0;
}

#endif // Kernel code
#endif
