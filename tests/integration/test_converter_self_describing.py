"""The converter's self-describing output, decoded independently and compared with legacy output."""

import struct

import pytest

from helpers import append_to_operations

STANDARD_FIELDS = {
    1: "type", 2: "peer", 3: "size", 4: "tag", 5: "cpu", 6: "nic",
    7: "depcnt", 8: "nDep", 9: "depIx", 10: "nSDep", 11: "sDepIx",
}
LEGACY_FIELDS = ["depcnt", "type", "peer", "size", "tag", "cpu", "nic", "nDep", "depIx", "nSDep", "sDepIx"]

SCHEDULE = """num_ranks 3
rank 0 {
l1: calc 1000 cpu 2
l2: send 8b to 1 tag 42 cpu 2 nic 1
l3: recv 8b from -1 tag -1 cpu 1 nic 1
l2 requires l1
l3 requires l2
l3 irequires l1
}
rank 1 {
l1: recv 8b from 0 tag 42
l2: calc 500
l2 requires l1
}
rank 2 {
}
"""


def bits(data, offset, width):
    return (int.from_bytes(data, "little") >> offset) & ((1 << width) - 1)


PREFIX = "<8sHQQIIQ" + "IB" * 3


def decode_self_describing(data):
    """(ranks, fields, index bits per rank); each rank is (nodes, dependents, roots), a node a dict
    of field values with None for ANY and sDepIx derived if absent. Checks padding, sizes and roots along
    the way."""
    magic, version, header_size, record_bits, field_count, rank_count, table, *count_encodings = \
        struct.unpack_from(PREFIX, data)
    assert magic == b"GOALSD01" and version == 4
    # (minimum, bits) of the node, dependency and root counts.
    count_encodings = list(zip(count_encodings[::2], count_encodings[1::2]))
    assert all(count_bits <= 32 for _, count_bits in count_encodings)
    offset = struct.calcsize(PREFIX)
    fields = []
    for _ in range(field_count):
        kind, value_type, width, wildcard, bit_offset, base, maximum, identity, encoding = \
            struct.unpack_from("<BBBBQQQIB", data, offset)
        offset += struct.calcsize("<BBBBQQQIB")
        if kind == 1:
            name = data[offset:offset + identity].decode()
            offset += identity
        else:
            assert kind == 0, "unknown field identity kind"
            name = STANDARD_FIELDS[identity]
        if value_type == 2 and base >= 1 << 63:
            base -= 1 << 64
        # A code decodes to base + code (offset encoding) or to its dictionary entry. Entries
        # are bit-packed relative to the base, the smallest one, in a width given by one byte.
        values = None
        if encoding == 1:
            entry_bits, offset = data[offset], offset + 1
            entry_bytes = ((maximum + 1) * entry_bits + 7) // 8
            entries = data[offset:offset + entry_bytes]
            offset += entry_bytes
            values = [base + bits(entries, index * entry_bits, entry_bits) for index in range(maximum + 1)]
            assert int.from_bytes(entries, "little") >> ((maximum + 1) * entry_bits) == 0, "dictionary padding"
            assert values[0] == base, "dictionary base is not its smallest value"
        else:
            assert encoding == 0, "unknown field encoding"
        assert values is None or values == sorted(set(values)), "dictionary is not ascending"
        fields.append((name, width, bit_offset, base, maximum, wildcard, values))
    assert offset == header_size, "wrong header extent"
    # The rank table ends the file: each rank's counts minus their minimum, bit-packed in rank order.
    entry_bits = sum(count_bits for _, count_bits in count_encodings)
    table_bytes = data[table:]
    assert len(table_bytes) == (rank_count * entry_bits + 7) // 8, "wrong rank table size"
    assert int.from_bytes(table_bytes, "little") >> (rank_count * entry_bits) == 0, "table padding is not zero"
    record_size = record_bits // 8
    start = header_size  # The rank data follows the header, rank after rank.
    ranks, widths = [], []
    for rank in range(rank_count):
        counts, bit = [], rank * entry_bits
        for minimum, count_bits in count_encodings:
            counts.append(minimum + bits(table_bytes, bit, count_bits))
            bit += count_bits
        node_count, edge_count, root_count = counts
        index_bits = max(1, (node_count - 1).bit_length())  # The fewest that index the rank's nodes.
        nodes = []
        for node_index in range(node_count):
            record = data[start + node_index * record_size:start + (node_index + 1) * record_size]
            assert len(record) == record_size, "truncated node record"
            node = {}
            for name, width, bit_offset, base, maximum, wildcard, values in fields:
                code = bits(record, bit_offset, width)
                if wildcard and code == maximum + 1:
                    node[name] = None
                else:
                    assert code <= maximum, f"invalid code for {name}"
                    node[name] = values[code] if values is not None else base + code
            assert int.from_bytes(record, "little") >> sum(f[1] for f in fields) == 0, "record padding is not zero"
            # The start dependents follow the finish dependents; readers derive sDepIx if absent.
            assert node.setdefault("sDepIx", node["depIx"] + node["nDep"]) == node["depIx"] + node["nDep"]
            nodes.append(node)
        appendix_start = start + node_count * record_size
        roots_start = appendix_start + (edge_count * index_bits + 7) // 8
        roots_size = (root_count * index_bits + 7) // 8
        appendix = data[appendix_start:roots_start]
        roots = data[roots_start:roots_start + roots_size]
        assert len(appendix) == roots_start - appendix_start and len(roots) == roots_size, "truncated index array"
        edges = [bits(appendix, i * index_bits, index_bits) for i in range(edge_count)]
        root_indices = [bits(roots, i * index_bits, index_bits) for i in range(root_count)]
        assert int.from_bytes(appendix, "little") >> (edge_count * index_bits) == 0, "appendix padding is not zero"
        assert int.from_bytes(roots, "little") >> (root_count * index_bits) == 0, "root padding is not zero"
        assert all(index < node_count for index in edges + root_indices), "index outside the rank"
        assert root_indices == [i for i, node in enumerate(nodes) if node["depcnt"] == 0], "wrong roots"
        start = roots_start + roots_size
        ranks.append((nodes, edges, root_indices))
        widths.append(index_bits)
    assert start == table, "the rank data does not end at the rank table"
    return ranks, fields, widths


def decode_legacy(data):
    magic, rank_count = struct.unpack_from("=QI", data)
    assert magic == 4223, "wrong legacy signature"
    ranks = []
    for rank in range(rank_count):
        begin, end = struct.unpack_from("=QQ", data, 14 + rank * 16)
        start, stop = begin + 8, end + 8  # Legacy offsets are relative to the byte after the magic.
        node_count, root_count = struct.unpack_from("=II", data, start)
        roots = list(struct.unpack_from(f"={root_count}I", data, start + 8))
        records_start = start + 8 + root_count * 4
        nodes = []
        for index in range(node_count):
            node = dict(zip(LEGACY_FIELDS, struct.unpack_from("=IBIQIBBIIII", data, records_start + index * 39)))
            if node["type"] != 3:
                for name in ["peer", "tag"]:
                    if node[name] == (1 << 32) - 1:
                        node[name] = None
            nodes.append(node)
        appendix_start = records_start + node_count * 39
        edges = list(struct.unpack_from(f"={(stop - appendix_start) // 4}I", data, appendix_start))
        ranks.append((nodes, edges, roots))
    return ranks


def assert_same_graphs(legacy, packed):
    assert len(legacy) == len(packed), "rank count changed"
    for rank, ((old_nodes, old_edges, old_roots), (nodes, edges, roots)) in enumerate(zip(legacy, packed)):
        assert (old_edges, old_roots, len(old_nodes)) == (edges, roots, len(nodes)), f"rank {rank}"
        for index, (old, node) in enumerate(zip(old_nodes, nodes)):
            for name, value in old.items():
                if old["type"] == 3 and name in ["peer", "tag"]:
                    continue  # Calculation placeholders have no meaning.
                assert node[name] == value, f"rank {rank}, node {index}, field {name}"


@pytest.fixture
def convert(converter, tmp_path):
    """Converts GOAL text to tmp_path/output.bin and returns the converter's result."""
    def convert(text, *options, success=True, **keywords):
        source = tmp_path / "input.goal"
        source.write_text(text)
        result = converter(source, tmp_path / "output.bin", *options, check=False, **keywords)
        assert (result.returncode == 0) == success, result.stdout + result.stderr
        return result
    return convert


@pytest.fixture
def output(tmp_path):
    return tmp_path / "output.bin"


def test_self_describing_is_the_default_format(convert, output):
    convert(SCHEDULE)
    default = output.read_bytes()
    convert(SCHEDULE, format="self-describing")
    assert output.read_bytes() == default
    convert(SCHEDULE, format="legacy")
    assert output.read_bytes() != default


def test_stores_the_legacy_graph(convert, output):
    convert(SCHEDULE, format="legacy")
    legacy = decode_legacy(output.read_bytes())
    convert(SCHEDULE)
    packed, _, index_bits = decode_self_describing(output.read_bytes())
    assert_same_graphs(legacy, packed)
    assert index_bits == [2, 1, 1]  # three, two and no nodes
    assert packed[0][1] == [1, 2, 2]
    assert packed[1][1] == [1]


# Every field that can use a dictionary uses one; depcnt and type stay offset-encoded.
def test_stores_the_legacy_graph_in_dictionaries(convert, output):
    convert(SCHEDULE, format="legacy")
    legacy = decode_legacy(output.read_bytes())
    convert(SCHEDULE, "--encoding", "dictionary")
    packed, fields, _ = decode_self_describing(output.read_bytes())
    assert_same_graphs(legacy, packed)
    offset = [field[0] for field in fields if field[6] is None]
    assert offset == ["depcnt", "type"]


SPARSE_SIZES = "num_ranks 1\nrank 0 {\n" + "".join(f"l{i}: calc {1 << (10 * (i % 4))}\n" for i in range(200)) + "}\n"


# Auto estimates the distinct sizes in the first pass and collects them in a second one.
def test_auto_collects_dictionaries_in_another_pass(convert, output):
    result = convert(SPARSE_SIZES, "--report-schema", "--progress")
    assert "collected dictionaries of rank 1/1" in result.stdout and "Three passes" in result.stdout
    _, fields, _ = decode_self_describing(output.read_bytes())
    assert {field[0]: field for field in fields}["size"][6] == [1, 1 << 10, 1 << 20, 1 << 30]
    result = convert(SPARSE_SIZES, "--report-schema", "--encoding", "offset")
    assert "Two passes" in result.stdout
    assert all(field[6] is None for field in decode_self_describing(output.read_bytes())[1])


# --read=parse-once keeps the parsed ranks in a temporary file next to the output, which the later
# passes read; --read=parse-each-pass parses the text in every pass instead. Both write the same
# bytes, and the temporary file is gone afterwards.
def test_parses_the_input_once_or_in_every_pass(convert, output, tmp_path):
    result = convert(SPARSE_SIZES, "--report-schema", "--read", "parse-once")
    assert "Input parsed once; the other 2 passes read the parsed ranks from a temporary file" in result.stdout
    parsed_once = output.read_bytes()
    result = convert(SPARSE_SIZES, "--report-schema", "--read", "parse-each-pass")
    assert "Input parsed in each of the 3 passes (--read=parse-each-pass)." in result.stdout
    assert output.read_bytes() == parsed_once
    assert not list(tmp_path.glob("txt2bin-ranks-*"))


def test_keeps_the_parsed_ranks_in_the_configured_directory(convert, output, tmp_path):
    convert(SCHEDULE)
    reference = output.read_bytes()
    directory = tmp_path / "scratch"
    directory.mkdir()
    result = convert(SCHEDULE, "--report-schema", "--read", "parse-once", "--temporary-directory", str(directory))
    assert "Input parsed once" in result.stdout and output.read_bytes() == reference
    assert not list(directory.iterdir())


# Only parsing once keeps a temporary file, so only it takes a directory for it.
@pytest.mark.parametrize("options", [["--read", "parse-each-pass"], ["--format", "legacy"]])
def test_rejects_a_temporary_directory_without_a_temporary_file(convert, tmp_path, options):
    result = convert(SCHEDULE, "--temporary-directory", str(tmp_path), *options, success=False)
    assert "--temporary-directory needs" in result.stderr, result.stderr


# Without a usable temporary directory, a regular file is parsed again in every pass.
def test_parses_again_when_the_temporary_file_fails(convert, output, tmp_path):
    convert(SCHEDULE)
    reference = output.read_bytes()
    result = convert(SCHEDULE, "--report-schema", "--read", "parse-once", "--temporary-directory", str(tmp_path / "absent"))
    assert "Warning: Cannot create a temporary file in" in result.stderr
    assert "later passes parse the input again instead" in result.stderr
    assert "as the temporary file failed: Cannot create a temporary file" in result.stdout
    assert output.read_bytes() == reference


# A pipe can be read only once: the later passes need the temporary file.
def test_converts_piped_input(converter, convert, output, tmp_path):
    convert(SPARSE_SIZES)
    reference = output.read_bytes()
    piped = tmp_path / "piped.bin"
    converter("/dev/stdin", piped, input=SPARSE_SIZES)
    assert piped.read_bytes() == reference
    for options, message in [(["--read", "parse-each-pass"], "can be read only once"),
                             (["--temporary-directory", str(tmp_path / "absent")],
                              "the input is not a regular file, so it cannot be parsed again instead")]:
        result = converter("/dev/stdin", piped, *options, input=SPARSE_SIZES, check=False)
        assert result.returncode != 0 and message in result.stderr, result.stderr
    # A scan needs a regular file too, so it parses the pipe once instead, with the same output.
    result = converter("/dev/stdin", piped, "--read", "scan-cpu", "--report-schema", input=SPARSE_SIZES)
    assert "The scan was given up: the input is not a regular file." in result.stdout
    assert piped.read_bytes() == reference
    # Legacy output takes a single pass, so it needs no temporary file.
    converter("/dev/stdin", piped, "--read", "parse-each-pass", format="legacy", input=SPARSE_SIZES)
    convert(SPARSE_SIZES, format="legacy")
    assert piped.read_bytes() == output.read_bytes()


def test_reads_standard_field_encodings(convert, output, tmp_path):
    config = tmp_path / "fields.toml"
    config.write_text('[standard]\nsize = "offset"\ntag = "dictionary"\n')
    convert(SPARSE_SIZES, config=config)
    by_name = {field[0]: field for field in decode_self_describing(output.read_bytes())[1]}
    assert by_name["size"][6] is None and by_name["tag"][6] == [0]
    config.write_text('[standard]\ndepcnt = "dictionary"\n')
    result = convert(SPARSE_SIZES, config=config, success=False)
    assert "'standard:depcnt' cannot use dictionary encoding" in result.stderr


def test_stores_the_reference_graph(convert, output, reference_case):
    reference = (reference_case / "schedule.goal").read_text()
    convert(reference, format="legacy")
    legacy = decode_legacy(output.read_bytes())
    convert(reference)
    assert_same_graphs(legacy, decode_self_describing(output.read_bytes())[0])


def test_report_and_progress_leave_the_output_unchanged(convert, output):
    reported = convert(SCHEDULE, "--report-schema", "--progress")
    with_report = output.read_bytes()
    # Auto stores size (8..1000, three values) in a dictionary, which takes another pass.
    for text in ["written to self-describing output", "Three passes", "analysed rank 3/3",
                 "collected dictionaries of rank 3/3", "written rank 3/3"]:
        assert text in reported.stdout
    assert "proposal only" not in reported.stdout
    convert(SCHEDULE)
    assert output.read_bytes() == with_report


def test_stores_custom_fields_in_declaration_order(convert, output, custom_fields):
    priorities = iter([-2, 4, 0, 1, 2])
    expected = []

    def attributes(line):
        gpu, priority = len(expected) % 3, next(priorities)
        expected.append((gpu, priority))
        return f" priority {priority} gpu_id {gpu}"

    result = convert(append_to_operations(SCHEDULE, attributes), "--report-schema", config=custom_fields)
    assert "legacy output does not store" not in result.stderr
    ranks, fields, _ = decode_self_describing(output.read_bytes())
    assert [(node["gpu_id"], node["priority"]) for nodes, _, _ in ranks for node in nodes] == expected
    assert [field[0] for field in fields][-2:] == ["gpu_id", "priority"]
    widths = {field[0]: field[1] for field in fields}
    assert (widths["gpu_id"], widths["priority"]) == (2, 3), "ranges were not inferred"


def test_keeps_64_bit_boundary_values(convert, output, custom_fields):
    convert("""num_ranks 1
rank 0 {
l1: calc 0 gpu_id 0 priority -9223372036854775808
l2: calc 18446744073709551615 priority 9223372036854775807 gpu_id 18446744073709551615
}
""", config=custom_fields)
    ranks, fields, _ = decode_self_describing(output.read_bytes())
    nodes = ranks[0][0]
    assert nodes[0]["priority"] == -(1 << 63)
    assert nodes[1]["gpu_id"] == (1 << 64) - 1
    assert nodes[1]["size"] == (1 << 64) - 1
    assert all(field[1] == 64 for field in fields if field[0] in ["gpu_id", "priority", "size"])


def test_stores_dictionary_fields_as_indices(convert, output, tmp_path):
    fields = tmp_path / "fields.toml"
    fields.write_text("""[[custom]]
name = "stream"
type = "unsigned"
encoding = "dictionary"
[[custom]]
name = "offset"
type = "signed"
encoding = "dictionary"
""")
    streams = iter([1 << 40, 7, 1 << 40, 123456, 7])
    offsets = iter([-(1 << 63), 5, 5, (1 << 63) - 1, -1])
    expected = []

    def attributes(line):
        expected.append((next(streams), next(offsets)))
        return f" stream {expected[-1][0]} offset {expected[-1][1]}"

    result = convert(append_to_operations(SCHEDULE, attributes), "--report-schema", "--encoding", "offset", config=fields)
    assert "dictionary (3 values)" in result.stdout and "dictionary (4 values)" in result.stdout
    ranks, decoded_fields, _ = decode_self_describing(output.read_bytes())
    assert [(node["stream"], node["offset"]) for nodes, _, _ in ranks for node in nodes] == expected
    by_name = {field[0]: field for field in decoded_fields}
    assert by_name["stream"][6] == [7, 123456, 1 << 40] and by_name["stream"][1] == 2
    assert by_name["offset"][6] == [-(1 << 63), -1, 5, (1 << 63) - 1] and by_name["offset"][1] == 2
    assert all(field[6] is None for field in decoded_fields if field[0] not in ["stream", "offset"])


# Renumbered fields store each value's rank among the field's values; readers see the rank.
def test_stores_renumbered_fields_as_ranks(convert, output, tmp_path):
    fields = tmp_path / "fields.toml"
    fields.write_text('[[custom]]\nname = "stream"\ntype = "signed"\nencoding = "renumber"\n')
    streams = [1 << 40, -7, 1 << 40, 123456, -7]
    values = iter(streams)
    result = convert(append_to_operations(SCHEDULE, lambda line: f" stream {next(values)}"), "--report-schema", config=fields)
    assert "renumber (3 values)" in result.stdout
    ranks, decoded_fields, _ = decode_self_describing(output.read_bytes())
    order = sorted(set(streams))
    assert [node["stream"] for nodes, _, _ in ranks for node in nodes] == [order.index(s) for s in streams]
    stream = {field[0]: field for field in decoded_fields}["stream"]
    assert stream[1] == 2 and stream[3] == 0 and stream[6] is None, "an offset field with base 0"


def test_requires_every_custom_field_on_every_operation(convert, custom_fields):
    result = convert("num_ranks 1\nrank 0 {\nl1: calc 5 gpu_id 2\n}\n",
                     config=custom_fields, success=False)
    assert "Missing custom field 'priority'" in result.stderr


def test_writes_empty_ranks(convert, output):
    convert("num_ranks 1\nrank 0 {\n}\n")
    assert decode_self_describing(output.read_bytes())[0] == [([], [], [])]


def test_sizes_indices_for_the_node_count(convert, output):
    convert("num_ranks 1\nrank 0 {\n" + "".join(f"l{i}: calc 1\n" for i in range(9)) + "}\n")
    ranks, _, index_bits = decode_self_describing(output.read_bytes())
    assert index_bits == [4]
    assert ranks[0][2] == list(range(9))


def test_rejects_unknown_formats(convert):
    convert(SCHEDULE, format="unknown", success=False)


def test_failed_analysis_keeps_an_existing_output(convert, output):
    output.write_bytes(b"keep existing output")
    convert(SCHEDULE.replace("calc 1000", "calc 18446744073709551616"), success=False)
    assert output.read_bytes() == b"keep existing output"


@pytest.mark.parametrize("alias", [False, True], ids=["same path", "symbolic link"])
def test_refuses_to_overwrite_its_input(converter, tmp_path, alias):
    source = tmp_path / "input.goal"
    source.write_text(SCHEDULE)
    output = source
    if alias:
        output = tmp_path / "input-alias.goal"
        output.symlink_to(source)
    result = converter(source, output, check=False)
    assert result.returncode != 0
    assert source.read_text() == SCHEDULE
