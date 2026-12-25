"""Build a standalone HTML file only after independent aggregate validation."""
import argparse
import json
from pathlib import Path

from check import check


def render(folder):
    verified = check(folder)
    template = Path(__file__).with_name("demo.html").read_text(encoding="utf-8")
    placeholder = '<script type="application/json" id="study">null</script>'
    if template.count(placeholder) != 1:
        raise ValueError("Missing or repeated dashboard placeholder")
    raw = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    data = {k: {"grid": raw[k]["grid"], "interval": raw[k]["interval"]}
            for k in ("pandalm", "mt_bench")}
    payload = json.dumps(data, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    html = template.replace(placeholder, placeholder.replace(">null<", ">" + payload + "<"))
    (folder / "index.html").write_text(html, encoding="utf-8")
    (folder / "verification.json").write_text(json.dumps(verified, indent=2) + "\n")
    print("Aggregate counts, budget limits, differences and interval arithmetic agreed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    render(parser.parse_args().folder)
