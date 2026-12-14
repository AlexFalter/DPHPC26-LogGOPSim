#!/usr/bin/env python3
"""Syntax edge cases on which the scan (a second GOAL parser) must agree with the re2c parser:
the same output for valid input, an error for invalid input."""
import sys

out = sys.argv[1]
P = "num_ranks 2\n"
R1 = "rank 1 {\nr: recv 8b from 0\n}\n"
cases = {
    # valid
    "v_glued_keywords": P + "rank 0 {\nl1:send8bto 1tag 5\nl2: calc5cpu 1\n}\nrank 1 {\nr: recv 8b from 0 tag 5\n}\n",
    "v_brace_comments": "// header\n\nnum_ranks 2 // two\nrank 0 { // zero\nl1: send 8b to 1\n} // end\nrank 1{\nr: recv 8b from 0\n}\n",
    "v_block_comment_line": P + "/* a block comment */\nrank 0 {\nl1: send 8b to 1\n}\n" + R1,
    "v_block_comment_multiline": P + "rank 0 {\n/* line one\n   line two */\nl1: send 8b to 1\n}\n" + R1,
    "v_no_final_newline": P + "rank 0 {\nl1: send 8b to 1\n}\nrank 1 {\nr: recv 8b from 0\n}",
    "v_mixed_crlf": P.replace("\n", "\r\n") + "rank 0 {\r\nl1: send 8b to 1\n}\r\n" + R1,
    "v_ops_on_brace_line": P + "rank 0 { l1: send 8b to 1\n}\n" + R1,
    "v_one_line_empty_rank": "num_ranks 3\nrank 0 {}\nrank 1 {\nl1: send 8b to 2\n}\nrank 2 {\nr: recv 8b from 1\n}\n",
    "v_all_empty_ranks": "num_ranks 3\nrank 0 {\n}\nrank 1 {\n}\nrank 2 {\n}\n",
    "v_label_21": P + "rank 0 {\nabcdefghijklmnopqrstu: send 8b to 1\nb: calc 1\nb requires abcdefghijklmnopqrstu\n}\n" + R1,
    "v_label_22": P + "rank 0 {\nabcdefghijklmnopqrstuv: send 8b to 1\nb: calc 1\nb requires abcdefghijklmnopqrstuv\n}\n" + R1,
    "v_label_200": P + "rank 0 {\n" + "x" * 200 + ": send 8b to 1\nb: calc 1\nb requires " + "x" * 200 + "\n}\n" + R1,
    "v_wildcards": P + "rank 0 {\nl1: send 8b to 1 tag 9\nl2: send 8b to 1 tag 10\n}\nrank 1 {\nr1: recv 8b from -1 tag -1\nr2: recv 8b from -1 tag 10\n}\n",
    "v_max_values": P + "rank 0 {\nl1: send 18446744073709551615b to 1 tag 4294967294 cpu 255 nic 255\nl2: calc 18446744073709551615\n}\nrank 1 {\nr: recv 18446744073709551615b from 0 tag 4294967294 cpu 255 nic 255\n}\n",
    "v_leading_zeros": P + "rank 0 {\nl1: send 0008b to 01 tag 007 cpu 01\n}\nrank 01 {\nr: recv 8b from 00 tag 7\n}\n",
    "v_same_labels_across_ranks": P + "rank 0 {\na: send 8b to 1\nb: calc 5\nb requires a\n}\nrank 1 {\nb: recv 8b from 0\na: calc 5\na requires b\n}\n",
    "v_unlabeled_ops": P + "rank 0 {\nsend 8b to 1\ncalc 100\nl: calc 5\n}\nrank 1 {\nrecv 8b from 0\n}\n",
    "v_duplicate_edge": P + "rank 0 {\na: calc 5\nb: send 8b to 1\nb requires a\nb requires a\nb irequires a\n}\n" + R1,
    "v_trailing_blanks": P + "rank 0 {   \nl1: send 8b to 1 \t \n}\t\n" + R1,
    "v_tag_minus_zero": P + "rank 0 {\nl1: send 8b to 1 tag -0\n}\nrank 1 {\nr: recv 8b from 0 tag 0\n}\n",
    "v_text_after_last_rank": P + "rank 0 {\nl1: send 8b to 1\n}\n" + R1 + "rank 2 {\nx: calc 5\n}\n",
    "v_garbage_after_last_rank": P + "rank 0 {\nl1: send 8b to 1\n}\n" + R1 + "this is not goal\n",
    "v_many_ranks_declared_late": "// c\n\t num_ranks\t2\n" + "rank 0 {\nl1: send 8b to 1\n}\n" + R1,
    "v_keyword_labels": P + "rank 0 {\nrequires: send 8b to 1\nirequires: calc 1\nto: calc 2\nfrom: calc 3\nb: calc 4\nnum_ranksx: calc 5\nirequires requires requires\nb irequires irequires\n}\n" + R1,
    # invalid
    "x_label_underscore_start": P + "rank 0 {\n_l: send 8b to 1\n}\n" + R1,
    "x_duplicate_label": P + "rank 0 {\na: send 8b to 1\na: calc 5\n}\n" + R1,
    "x_dep_before_label": P + "rank 0 {\nb requires a\na: send 8b to 1\nb: calc 1\n}\n" + R1,
    "x_undefined_label": P + "rank 0 {\na: send 8b to 1\nb requires zz\n}\n" + R1,
    "x_tag_too_big": P + "rank 0 {\nl1: send 8b to 1 tag 4294967296\n}\n" + R1,
    "x_cpu_256": P + "rank 0 {\nl1: send 8b to 1 cpu 256\n}\n" + R1,
    "x_send_any": P + "rank 0 {\nl1: send 8b to -1\n}\n" + R1,
    "x_peer_out_of_range": P + "rank 0 {\nl1: send 8b to 2\n}\n" + R1,
    "x_size_overflow": P + "rank 0 {\nl1: calc 18446744073709551616\n}\n" + R1,
    "x_num_ranks_zero": "num_ranks 0\n",
    "x_num_ranks_twice": P + P + "rank 0 {\nl1: send 8b to 1\n}\n" + R1,
    "x_ranks_out_of_order": P + R1 + "rank 0 {\nl1: send 8b to 1\n}\n",
    "x_op_outside_rank": P + "l0: calc 5\nrank 0 {\nl1: send 8b to 1\n}\n" + R1,
    "x_missing_rank": P + "rank 0 {\nl1: calc 5\n}\n",
    "x_unclosed_rank": P + "rank 0 {\nl1: send 8b to 1\n" + R1,
    "x_dep_trailing_comment": P + "rank 0 {\na: calc 5\nb: send 8b to 1\nb requires a // why\n}\n" + R1,
    "x_op_trailing_comment": P + "rank 0 {\nl1: send 8b to 1 // c\n}\n" + R1,
    "x_attr_glued": P + "rank 0 {\nl1: send 8b to 1 tag5\n}\n" + R1,
    "x_duplicate_attr": P + "rank 0 {\nl1: send 8b to 1 tag 5 tag 5\n}\n" + R1,
    "x_tag_on_calc": P + "rank 0 {\nl1: calc 5 tag 1\nl2: send 8b to 1\n}\n" + R1,
    "x_cr_in_line": P + "rank 0 {\nl1:\rsend 8b to 1\n}\n" + R1,
    "x_empty_file": "",
    "x_num_ranks_after_rank": "rank 0 {\nl1: calc 5\n}\nnum_ranks 1\n",
    "x_negative_size": P + "rank 0 {\nl1: calc -5\n}\n" + R1,
}
for name, text in cases.items():
    with open(f"{out}/{name}.goal", "w", newline="") as f:
        f.write(text)
