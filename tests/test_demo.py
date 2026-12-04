"""The demo page of paper 3 (docs/demo/index.html) is exactly what scripts/build_demo.py writes from the committed files."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_demo_page_rebuilds_the_same(tmp_path):
    out = tmp_path / "index.html"
    p = subprocess.run([sys.executable, "scripts/build_demo.py", str(out)], cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr
    committed = open(os.path.join(ROOT, "docs", "demo", "index.html"), encoding="utf-8").read()
    assert out.read_text(encoding="utf-8") == committed, "docs/demo/index.html is stale: run python scripts/build_demo.py"
