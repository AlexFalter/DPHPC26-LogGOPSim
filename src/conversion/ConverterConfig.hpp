#ifndef LOGGOPSIM_CONVERTERCONFIG_HPP
#define LOGGOPSIM_CONVERTERCONFIG_HPP

#include "trace_format/RecordLayout.hpp"

#include <istream>
#include <span>
#include <vector>

namespace traceschema {

// The converter configuration (config/txt2bin.toml): what the output holds, namely how the
// standard fields are encoded and the custom fields every operation carries. How a run reads its
// input (txt2bin --read) does not change the output, so it is a command-line option instead.
struct ConverterConfig {
    StandardEncodingModes standard_encodings = create_standard_encoding_modes(EncodingMode::Auto);
    std::vector<FieldValueInfo> custom_fields; // In declaration order, which is storage order.
};

void validate_custom_fields(std::span<const FieldValueInfo> fields);

// Reads a [standard] table of field names to encodings and [[custom]] declarations. Fields without an encoding of their own use default_encoding; custom ranges come from
// operation values.
[[nodiscard]] ConverterConfig read_converter_config(std::istream& input,
                                                    EncodingMode default_encoding = EncodingMode::Auto);

} // namespace traceschema
#endif
