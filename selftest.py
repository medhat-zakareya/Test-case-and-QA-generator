"""Check the QA project runs end to end. Run: python selftest.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import export
import testgen

HERE = Path(__file__).parent
OUT = HERE / "output"
OUT.mkdir(exist_ok=True)

res = testgen.generate((HERE / "samples" / "requirements.txt").read_text(encoding="utf-8"))
assert res["test_cases"], "no test cases"
assert all(tc["id"] and tc["steps"] and tc["expected"] for tc in res["test_cases"])
types = sorted({tc["type"] for tc in res["test_cases"]})
print(f"[{res['mode']}] {len(res['test_cases'])} test cases, types: {types}, {len(res['ambiguities'])} ambiguities")

xlsx = export.test_suite_to_xlsx(res)
(OUT / "test_suite.xlsx").write_bytes(xlsx)
print(f"Excel export OK -> {OUT / 'test_suite.xlsx'}")
print("QA PROJECT OK")
