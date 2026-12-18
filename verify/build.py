"""Run every verifier over its design range. Writes site/src/data.json and lean/Certificates/*.lean.

Nothing on the site is typed in by hand: verdicts, witnesses and timings come from here.
"""
import json
import re
from pathlib import Path

import alkahest
import cell
import disk
import lander
import listings
from common import SAMPLES

ROOT = Path(__file__).resolve().parent.parent
LEAN = ROOT / "lean" / "Certificates"


def lean_file(name, sources):
    """Join certificates into one module, each in its own namespace."""
    body = []
    for i, src in enumerate(sources):
        src = re.sub(r"^import .*$", "", src, flags=re.M).strip()
        body.append(f"namespace {name}.C{i}\n\n{src}\n\nend {name}.C{i}")
    (LEAN / f"{name}.lean").write_text("import Mathlib.Tactic\n\n" + "\n\n".join(body) + "\n")


def main():
    LEAN.mkdir(parents=True, exist_ok=True)
    for old in LEAN.glob("*.lean"):
        old.unlink()
    data = {"alkahest": alkahest.__version__, "samples": SAMPLES}
    modules = []
    for name, mod in (("disk", disk), ("cell", cell), ("lander", lander)):
        rows = []
        for d in mod.DESIGNS:
            r = mod.verify(d)
            lean = r.pop("lean", None)
            if lean:
                lean = [lean] if isinstance(lean, str) else lean
                r["lean"] = f"{name.capitalize()}{d}"
                r["theorems"] = sum(len(re.findall(r"^theorem ", s, flags=re.M)) for s in lean)
                lean_file(r["lean"], lean)
                modules.append(r["lean"])
            rows.append(r)
            print(name, d, r["verdict"], f"{r['ms']:.0f} ms", "nominal", r["nominal"]["pass"],
                  "sample failures", r["samples"]["failures"], flush=True)
        data[name] = rows
    shown = listings.run_all(data)   # after the timed runs, so it cannot disturb them
    (ROOT / "site" / "src").mkdir(parents=True, exist_ok=True)
    (ROOT / "site" / "src" / "listings.json").write_text(json.dumps(shown, indent=1))
    for r in data["lander"]:
        r.pop("P", None)
    (ROOT / "lean" / "Certificates.lean").write_text("".join(f"import Certificates.{m}\n" for m in modules))
    out = ROOT / "site" / "src" / "data.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1))


if __name__ == "__main__":
    main()
