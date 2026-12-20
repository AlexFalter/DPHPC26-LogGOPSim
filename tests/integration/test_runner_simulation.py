"""Correctness of complete simulations for each decoder, separate from bench/ timings."""

import os
import re

import pytest

from helpers import host_times, run
from test_simulation_equivalence import ping_pong


def simulate_with_runner(executable, trace, runner, tmp_path, *options, require_orc=False):
    result = run([executable, "-f", trace, *options], env={
        **os.environ, "LOGGOPSIM_DECODER": runner, "LOGGOPSIM_TRACE_DECODER": "1",
        "LOGGOPSIM_JIT_CACHE": str(tmp_path / "jit-cache")})
    actual = re.findall(r"^Trace decoder: (\w+)$", result.stderr, re.MULTILINE)
    assert len(actual) == 1, result.stderr
    if actual[0] != runner:
        if runner == "orc" and actual == ["plan"] and not require_orc:
            pytest.skip("LLVM ORC is not available; simulator reported the plan fallback")
        pytest.fail(f"requested {runner}, but the simulator used {actual[0]}: {result.stderr}")
    return result


@pytest.mark.parametrize("runner", ["plan", "jit", "orc"])
@pytest.mark.parametrize("delay", [0, 1000000], ids=["receive first", "message first"])
@pytest.mark.parametrize("threshold", [1, 65535], ids=["rendezvous", "eager"])
def test_runners_reproduce_legacy_simulation(runner, delay, threshold, converter, loggopsim, tmp_path, request):
    text = ping_pong(delay)
    legacy = converter.convert_text(text, tmp_path, "legacy.bin", format="legacy")
    packed = converter.convert_text(text, tmp_path, "packed.bin")
    expected = host_times(run([loggopsim, "-f", legacy, "-S", threshold]).stdout)
    assert len(expected) == 3
    original = packed.read_bytes()
    result = simulate_with_runner(loggopsim, packed, runner, tmp_path, "-S", threshold,
                                  require_orc=request.config.getoption("--require-orc"))
    assert host_times(result.stdout) == expected
    assert packed.read_bytes() == original
