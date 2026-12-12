"""The scan (txt2bin --read=auto, the default, scan-cpu or scan-gpu, and the scan to disk, forced
with TXT2BIN_FORCE_DISK_SCAN) through the command line: the output and errors of parsing, and an
input that really is scanned instead of falling back to parsing; on the GPU only in builds with a
GPU scan (--gpu-scan METAL or CUDA)."""

import os

import pytest

from helpers import Converter, append_to_operations

# Sends, wildcard receives, calculations, both dependency kinds, custom values and an empty rank.
SCHEDULE = append_to_operations("""num_ranks 4
rank 0 {
l1: calc 1000 cpu 2
l2: send 8b to 1 tag 42 cpu 2 nic 1
l3: recv 1048576b from -1 tag -1 cpu 1 nic 1
l2 requires l1
l3 irequires l2
}
rank 1 {
l1: recv 8b from 0 tag 42
l2: send 8b to 3 tag 7
l2 requires l1
}
rank 2 {
}
rank 3 {
l1: recv 8b from 1 tag 7
l2: calc 5
l2 requires l1
}
""", lambda line: f" gpu_id {len(line)} priority {-len(line)}")


# "disk" is --read=scan-cpu with the scan to disk forced, as on inputs whose columns do not fit.
SCANS = ["auto", "scan-cpu", "scan-gpu", "disk"]


@pytest.fixture
def convert(converter, custom_fields, tmp_path):
    """Converts GOAL text read in a way of --read; returns the result and the output's bytes."""
    def convert(text, read, *options, check=True, fields=True):
        source = tmp_path / "input.goal"
        source.write_text(text)
        config = tmp_path / ("fields.toml" if fields else "empty.toml")
        config.write_text(custom_fields.read_text() if fields else "")
        output = tmp_path / f"{read}.bin"
        env = {**os.environ, "TXT2BIN_FORCE_DISK_SCAN": "1"} if read == "disk" else None
        result = Converter(converter.executable, config)(
            source, output, "--report-schema", "--read", "scan-cpu" if read == "disk" else read, *options,
            check=check, env=env)
        return result, output.read_bytes() if result.returncode == 0 else None
    return convert


def check_scanned(result, read, gpu_scan):
    """The input was scanned: on CPU threads always, on the GPU where the build has a GPU scan."""
    if read == "auto":
        assert "Input scanned once on CPU threads (--read=auto)." in result.stdout, result.stdout + result.stderr
    elif read == "scan-cpu":
        assert "Input scanned once on CPU threads (--read=scan-cpu)." in result.stdout, result.stdout + result.stderr
    elif read == "disk":
        assert ("Input scanned once on CPU threads into temporary files (--read=scan-cpu), as forced by "
                "TXT2BIN_FORCE_DISK_SCAN.") in result.stdout, result.stdout + result.stderr
    elif gpu_scan in ("METAL", "CUDA"):
        assert "Input scanned once on the GPU (--read=scan-gpu)." in result.stdout, result.stdout + result.stderr
    elif gpu_scan == "OFF":
        assert "The scan was given up: this txt2bin was built without a GPU scan" in result.stdout, result.stdout


@pytest.mark.parametrize("read", SCANS)
@pytest.mark.parametrize("encoding", ["auto", "offset", "dictionary", "renumber"])
def test_writes_what_parsing_writes(convert, gpu_scan, read, encoding):
    parsed, expected = convert(SCHEDULE, "parse-once", "--encoding", encoding)
    scanned, actual = convert(SCHEDULE, read, "--encoding", encoding)
    assert actual == expected
    check_scanned(scanned, read, gpu_scan)
    # The statistics, hence the reports, match too; only the line on how the input was read differs.
    assert scanned.stdout.splitlines()[:-1] == parsed.stdout.splitlines()[:-1]


# A Schedgen schedule, without custom fields.
@pytest.mark.parametrize("read", SCANS)
def test_writes_the_reference_schedule_alike(convert, reference_case, gpu_scan, read):
    text = (reference_case / "schedule.goal").read_text()
    _, expected = convert(text, "parse-once", fields=False)
    scanned, actual = convert(text, read, fields=False)
    assert actual == expected
    check_scanned(scanned, read, gpu_scan)


# Valid GOAL the scan does not read is parsed once instead, with the same output.
@pytest.mark.parametrize("read", SCANS)
def test_parses_what_the_scan_does_not_read(convert, read):
    text = SCHEDULE.replace("}\nrank 2 {\n}\n", "} rank 2 {\n}\n")
    _, expected = convert(text, "parse-once")
    scanned, actual = convert(text, read)
    assert actual == expected
    # A scan that was asked for warns; the default falls back quietly.
    assert ("the input is parsed instead" in scanned.stderr) == (read != "auto"), scanned.stderr
    assert "Input parsed once;" in scanned.stdout
    assert "The scan was given up: the scan does not read line" in scanned.stdout


# Invalid input fails with the parser's error, as without the scan.
@pytest.mark.parametrize("read", ["parse-once", *SCANS])
@pytest.mark.parametrize("change, error", [
    (("l2 requires l1\n}\nrank 2", "l2 requires l9\n}\nrank 2"), "undefined label 'l9'"),
    (("send 8b to 3 tag 7", "send 8b to 4 tag 7"), "Peer is outside num_ranks"),
    (("l1: calc 1000 cpu 2", "l1: calc 1000 cpu 256"), "cpu exceeds 255"),
], ids=["label", "peer", "cpu"])
def test_reports_the_parsers_errors(convert, read, change, error):
    text = SCHEDULE.replace(*change)
    assert text != SCHEDULE
    result, _ = convert(text, read, check=False)
    assert result.returncode != 0 and error in result.stderr, result.stderr


# Every scan goes to disk if the columns would not fit --memory-limit, which also bounds the
# dictionary pass, so the output is compared with parsing under the same limit. The scan to disk
# runs on CPU threads, also for scan-gpu.
@pytest.mark.parametrize("read", ["auto", "scan-cpu", "scan-gpu"])
def test_scans_to_disk_beyond_the_memory_limit(convert, read):
    _, expected = convert(SCHEDULE, "parse-once", "--memory-limit", "1K")
    scanned, actual = convert(SCHEDULE, read, "--memory-limit", "1K")
    assert actual == expected
    assert (f"Input scanned once on CPU threads into temporary files (--read={read}), as its columns did not fit "
            "in memory: its columns could need up to ") in scanned.stdout, scanned.stdout + scanned.stderr


@pytest.mark.parametrize("limit", ["0", "1T", "K", "-5", "99999999999999999999"])
def test_rejects_an_invalid_memory_limit(convert, limit):
    result, _ = convert(SCHEDULE, "auto", "--memory-limit", limit, check=False)
    assert result.returncode != 0 and "--memory-limit must be a positive number of bytes" in result.stderr, result.stderr


# Without --read, txt2bin scans on CPU threads.
def test_scans_by_default(converter, custom_fields, tmp_path):
    source, output = tmp_path / "input.goal", tmp_path / "default.bin"
    source.write_text(SCHEDULE)
    result = Converter(converter.executable, custom_fields)(source, output, "--report-schema")
    assert "Input scanned once on CPU threads (--read=auto)." in result.stdout, result.stdout + result.stderr
