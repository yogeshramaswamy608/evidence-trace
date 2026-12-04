"""The frozen confirmatory numbers of paper 3 come back the same on every push (docs/confirmatory.md)."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_confirmatory_numbers_unchanged():
    p = subprocess.run([sys.executable, "scripts/check_confirmatory.py"], cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr
