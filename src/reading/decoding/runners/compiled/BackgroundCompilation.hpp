#ifndef LOGGOPSIM_BACKGROUNDCOMPILATION_HPP
#define LOGGOPSIM_BACKGROUNDCOMPILATION_HPP

#include "reading/decoding/runners/compiled/CompiledRunner.hpp"

#include <atomic>
#include <functional>
#include <optional>
#include <string_view>
#include <thread>
#include <utility>

namespace traceschema {

// A compilation of a decode plan that runs while the reader keeps decoding with another runner.
// The adaptive runner polls it between node reads and switches once it is done.
class BackgroundCompilation {
public:
    virtual ~BackgroundCompilation() = default; // must not wait long: a short run may end first

    // Nothing while compiling; afterwards the compiled code, which is empty if compilation failed.
    [[nodiscard]] virtual std::optional<CompiledCode> poll() = 0;
    // The registry name of the runner that executes the result, such as "jit".
    [[nodiscard]] virtual std::string_view get_name() const = 0;
};

// Runs an in-process compiler on a thread. An in-process compilation cannot be cancelled, so the
// destructor waits for it; it is used only for compilers that take milliseconds (LLVM ORC).
class ThreadCompilation final : public BackgroundCompilation {
public:
    ThreadCompilation(std::function<CompiledCode()> compile, std::string_view name)
        : name_(name), thread_([this, compile = std::move(compile)] {
              result_ = compile();
              done_.store(true, std::memory_order_release);
          }) {}
    ThreadCompilation(const ThreadCompilation&) = delete;
    ThreadCompilation& operator=(const ThreadCompilation&) = delete;
    ~ThreadCompilation() override { thread_.join(); }

    [[nodiscard]] std::optional<CompiledCode> poll() override {
        if (!done_.load(std::memory_order_acquire)) return std::nullopt;
        return result_;
    }
    [[nodiscard]] std::string_view get_name() const override { return name_; }

private:
    std::string_view name_; // a string literal from the registry
    CompiledCode result_;   // written by the thread before done_ is set
    std::atomic<bool> done_{false};
    std::thread thread_;    // last: starts after the members it uses are initialized
};

} // namespace traceschema
#endif
