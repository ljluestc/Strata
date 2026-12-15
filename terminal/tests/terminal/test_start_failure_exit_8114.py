"""#8114: a failed allocation just after "session is up" ends the engine with exit code 1 and runs no destructors.

On Windows, `return 1` from main on "the embedding buffer failed" ran the destructors of the half-built session, and one of them
read 0xFFFFFFFFFFFFFFFF (0xc0000005 and a WER dialog, reported 3 of 3 on an RTX 5060 Laptop while the #5708 state lasted).  The engine
now flushes stdout and stderr and calls std::_Exit(1) there, as it does after a fault (#224).  This pins the source: no GPU."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT.parent / "engine" / "src" / "program" / "generate.cpp"


class StartFailureExit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = SRC.read_text(encoding="utf-8")
        start = text.index("auto exit_start_failed = []")
        cls.helper = text[start:text.index("};", start)]
        cls.region = text[start:text.index("int* d_next = nullptr;", start) + 400]

    def test_the_helper_flushes_and_exits_with_1(self):
        self.assertIn("std::fflush(stdout);", self.helper)
        self.assertIn("std::fflush(stderr);", self.helper)
        self.assertIn("std::_Exit(1);", self.helper)
        self.assertNotIn("return", self.helper)

    def test_both_buffers_use_it_and_keep_their_messages(self):
        for what in ("the embedding buffer failed", "the sampler output buffer failed"):
            self.assertRegex(self.region, r'exit_start_failed\("' + re.escape(what) + r'"\)', what)
        self.assertNotIn("return 1;", self.region.split("the sampler output buffer failed")[0])


if __name__ == "__main__":
    unittest.main()
