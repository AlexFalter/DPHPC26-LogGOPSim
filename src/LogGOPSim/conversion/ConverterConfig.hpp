#ifndef LOGGOPSIM_CONVERTERCONFIG_HPP
#define LOGGOPSIM_CONVERTERCONFIG_HPP

#include "trace_format/RecordLayout.hpp"

#include <filesystem>
#include <istream>
#include <optional>
#include <span>
#include <vector>

namespace traceschema {

// How txt2bin reads its input over several passes.
struct ConversionSettings {
    // Parse the GOAL text in every pass instead of keeping the parsed ranks in a temporary file.
    bool reparse = false;
    // Where the temporary file goes; nullopt: the output file's directory.
    std::optional<std::filesystem::path> temporary_directory;
};

// The converter configuration (config/txt2bin.toml): how the standard fields are encoded, the
// custom fields every operation carries, and how the input is read.
struct ConverterConfig {
    StandardEncodingModes standard_encodings = create_standard_encoding_modes(EncodingMode::Auto);
    std::vector<FieldValueInfo> custom_fields; // In declaration order, which is storage order.
    ConversionSettings conversion;
};

void validate_custom_fields(std::span<const FieldValueInfo> fields);

// Reads a [standard] table of field names to encodings, [[custom]] declarations and a [conversion]
// table. Fields without an encoding of their own use default_encoding; custom ranges come from
// operation values.
[[nodiscard]] ConverterConfig read_converter_config(std::istream& input,
                                                    EncodingMode default_encoding = EncodingMode::Auto);

} // namespace traceschema
#endif
