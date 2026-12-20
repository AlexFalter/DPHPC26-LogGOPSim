#ifndef LOGGOPSIM_CCOMPILER_HPP
#define LOGGOPSIM_CCOMPILER_HPP

#include "reading/decoding/DecodePlan.hpp"
#include "reading/decoding/runners/compiled/BackgroundCompilation.hpp"
#include "reading/decoding/runners/compiled/CompiledRunner.hpp"

#include <memory>

namespace traceschema {

// Writes the plan as C source, compiles it with the system compiler and loads the library.
// LOGGOPSIM_JIT_CC selects the compiler (default cc), LOGGOPSIM_JIT_CACHE the cache directory
// (default $XDG_CACHE_HOME or ~/.cache, subdirectory loggopsim-jit). Unloadable cache entries are
// rebuilt. Returns an empty result if compilation fails.
[[nodiscard]] CompiledCode compile_with_c(const DecodePlan& plan);

// The plan's library if the cache already holds it, without compiling; empty otherwise.
[[nodiscard]] CompiledCode load_cached_c(const DecodePlan& plan);

// Starts the compiler as a child process and returns at once; nothing without a cache directory.
// Destroying the result before it is done kills the compiler and leaves the cache unchanged.
[[nodiscard]] std::unique_ptr<BackgroundCompilation> start_c_compilation(const DecodePlan& plan);

// Whether the compiler (LOGGOPSIM_JIT_CC or cc) is on the PATH.
[[nodiscard]] bool has_c_compiler();

} // namespace traceschema
#endif
