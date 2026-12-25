"""Stdlib test runner: no pytest/Flask install needed for core tests.
Flask endpoint test is skipped (reported) when Flask is unavailable.
Usage: python3 run_tests.py"""
import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location(
    "test_sehatcall", os.path.join(os.path.dirname(__file__), "tests", "test_sehatcall.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

passed = failed = skipped = 0
for name in sorted(dir(mod)):
    if not name.startswith("test_"):
        continue
    try:
        getattr(mod, name)()
        print("PASS", name); passed += 1
    except ModuleNotFoundError as e:
        print("SKIP", name, "-", e); skipped += 1
    except Exception as e:  # noqa: BLE001
        print("FAIL", name, "-", repr(e)); failed += 1
print(f"{passed} passed, {failed} failed, {skipped} skipped")
raise SystemExit(1 if failed else 0)
