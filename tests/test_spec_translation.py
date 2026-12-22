"""Hash gate: generated tests must match their .ptest sources.

a stale translation is a false claim (tdd-process SPEC 7.3): if a
.ptest case changes without retranslating, or a generated file is
hand-edited, this fails the suite. fix is always amend the case,
then `python3 tools/translate_ptest.py`.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import translate_ptest as translator  # noqa: E402


class SpecTranslationTest(unittest.TestCase):
    def test_generated_tests_match_ptest_sources(self):
        problems = translator.translate_all(check=True)
        self.assertEqual(problems, [])

    def test_every_feature_has_cases(self):
        sources = sorted(translator.SPEC_DIR.glob("*.ptest"))
        self.assertGreaterEqual(len(sources), 6)
        for src in sources:
            parsed = translator.parse(src.read_text(), src.name)
            self.assertTrue(parsed["header"].get("feature"), src.name)
            self.assertGreaterEqual(len(parsed["cases"]), 3, src.name)


if __name__ == "__main__":
    unittest.main()
