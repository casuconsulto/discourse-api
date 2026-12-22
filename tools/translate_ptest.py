#!/usr/bin/env python3
"""Deterministic translator: tests/spec/*.ptest -> tests/test_*_from_spec.py.

minimum viable form of the tdd-process pseudolanguage pipeline
(~/workspace/tdd-process/SPEC.md section 7): each case becomes exactly
one unittest method whose docstring is the case text and whose body
runs the case's given/when/expect lines through the step registry in
tests/spec_steps.py (fixtures implemented once, per section 7.3).
`pending:` cases become skipped tests that report as pending.
generated files carry source path + sha256 header and are never
hand-edited; `--check` (also wired into the suite) fails on any
drift between a .ptest source and its generated file.

usage:
  python3 tools/translate_ptest.py           # translate all
  python3 tools/translate_ptest.py --check   # fail on drift, write nothing
"""

import hashlib
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_DIR = ROOT / "tests" / "spec"
TESTS_DIR = ROOT / "tests"
STEP_PREFIXES = ("given ", "when ", "expect ", "always: ", "never: ")


class PtestError(ValueError):
    """A .ptest source that cannot be translated as written."""


def parse(text, source_name="<ptest>"):
    """Parse one .ptest source into {header, cases:[{name,pending,lines}]}."""
    header, cases, current = {}, [], None
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        pending = False
        rest = line
        if rest.startswith("pending:"):
            pending = True
            rest = rest[len("pending:"):].strip()
        if rest.startswith("case:"):
            name = rest[len("case:"):].strip()
            if not name:
                raise PtestError(f"{source_name}:{lineno}: case with no name")
            current = {"name": name, "pending": pending, "lines": []}
            cases.append(current)
            continue
        if current is None:
            m = re.match(r"^(subject|feature|author|source):\s*(.+)$", line)
            if not m:
                raise PtestError(
                    f"{source_name}:{lineno}: expected header or case:, "
                    f"got {line!r}")
            header[m.group(1)] = m.group(2)
            continue
        if line.startswith(STEP_PREFIXES):
            current["lines"].append(line)
            continue
        raise PtestError(
            f"{source_name}:{lineno}: unrecognized line {line!r} "
            "(vocabulary: given/when/expect/always:/never:, case:, "
            "pending: case:)")
    if not cases:
        raise PtestError(f"{source_name}: no cases")
    seen = set()
    for case in cases:
        if case["name"] in seen:
            raise PtestError(f"{source_name}: duplicate case {case['name']!r}")
        seen.add(case["name"])
        if not any(l.startswith("expect ") for l in case["lines"]):
            raise PtestError(
                f"{source_name}: case {case['name']!r} has no expect line")
    return {"header": header, "cases": cases}


def _slug(name):
    s = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return s[:70] or "case"


def _class_name(stem):
    return "".join(p.capitalize() for p in re.split(r"[^a-z0-9]+", stem)
                   if p) + "FromSpecTest"


def render(ptest_path, text, known_steps=None):
    """Render the generated test module for one .ptest source (str)."""
    rel = ptest_path.relative_to(ROOT).as_posix() \
        if ptest_path.is_relative_to(ROOT) else ptest_path.name
    parsed = parse(text, rel)
    digest = hashlib.sha256(text.encode()).hexdigest()
    out = [
        f'"""generated from {rel}',
        f"source sha256: {digest}",
        "generator: tools/translate_ptest.py (deterministic, no timestamp)",
        "do not edit — amend the case in the .ptest source and retranslate:",
        "  python3 tools/translate_ptest.py",
        '"""',
        "",
        "import unittest",
        "",
        "from spec_steps import SpecWorld, run_steps",
        "",
        "",
        f"class {_class_name(ptest_path.stem)}(SpecWorld):",
    ]
    for i, case in enumerate(parsed["cases"], 1):
        if known_steps is not None and not case["pending"]:
            for line in case["lines"]:
                if line not in known_steps:
                    raise PtestError(
                        f"{rel}: case {case['name']!r}: unknown step "
                        f"{line!r} (implement it in tests/spec_steps.py, "
                        "or mark the case pending:)")
        method = f"test_{i:02d}_{_slug(case['name'])}"
        if case["pending"]:
            out.append(f'    @unittest.skip("pending: {case["name"]}")')
        out.append(f"    def {method}(self):")
        doc = [f"case: {case['name']}"] + case["lines"]
        out.append('        """' + "\n        ".join(doc) + '"""')
        out.append("        run_steps(self, [")
        for line in case["lines"]:
            out.append(f"            {line!r},")
        out.append("        ])")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def generated_path(ptest_path):
    return TESTS_DIR / f"test_{ptest_path.stem.replace('-', '_')}_from_spec.py"


def load_known_steps():
    """Step registry keys from tests/spec_steps.py, or None if absent."""
    steps_file = TESTS_DIR / "spec_steps.py"
    if not steps_file.is_file():
        return None
    spec = importlib.util.spec_from_file_location("spec_steps", steps_file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("spec_steps", mod)
    spec.loader.exec_module(mod)
    return set(mod.STEPS)


def translate_all(check=False):
    """Translate (or with check=True, verify) every .ptest. Returns problems."""
    known = load_known_steps()
    problems = []
    sources = sorted(SPEC_DIR.glob("*.ptest"))
    if not sources:
        return [f"no .ptest sources in {SPEC_DIR}"]
    expected_files = set()
    for src in sources:
        dst = generated_path(src)
        expected_files.add(dst.name)
        try:
            rendered = render(src, src.read_text(), known)
        except PtestError as exc:
            problems.append(str(exc))
            continue
        if check:
            if not dst.is_file():
                problems.append(f"{dst.name}: missing generated file for "
                                f"{src.name}; run tools/translate_ptest.py")
            elif dst.read_text() != rendered:
                problems.append(
                    f"{dst.name}: hash/content mismatch with {src.name} "
                    "(stale translation); amend the case and retranslate "
                    "with tools/translate_ptest.py — never hand-edit "
                    "generated tests")
        else:
            dst.write_text(rendered)
    for orphan in sorted(TESTS_DIR.glob("test_*_from_spec.py")):
        if orphan.name not in expected_files:
            problems.append(f"{orphan.name}: generated file with no "
                            ".ptest source")
    return problems


def main(argv):
    check = "--check" in argv
    problems = translate_all(check=check)
    for p in problems:
        print(f"ptest: {p}", file=sys.stderr)
    if problems:
        return 1
    n = len(list(SPEC_DIR.glob("*.ptest")))
    print(f"ptest: {n} source(s) "
          + ("in sync with generated tests" if check else "translated"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
