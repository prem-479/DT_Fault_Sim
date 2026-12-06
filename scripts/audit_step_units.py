#!/usr/bin/env python3
"""Inspect explicit STEP unit declarations in project CAD files, without a GUI."""
from pathlib import Path
import re
ROOT = Path.cwd()
CAD = ROOT / "l"
OUT = ROOT / "outputs" / "STEP_UNIT_AUDIT.md"
PATTERNS = [
    ("millimetre SI unit", re.compile(r"SI_UNIT\s*\(\s*\.MILLI\.\s*,\s*\.METRE\.\s*\)", re.I)),
    ("metre SI unit", re.compile(r"SI_UNIT\s*\(\s*\$\s*,\s*\.METRE\.\s*\)", re.I)),
    ("inch conversion unit", re.compile(r"CONVERSION_BASED_UNIT\s*\(\s*['\"]INCH", re.I)),
    ("foot conversion unit", re.compile(r"CONVERSION_BASED_UNIT\s*\(\s*['\"]FOOT", re.I)),
]
SCHEMA_RE = re.compile(r"FILE_SCHEMA\s*\(\s*\(([^)]*)", re.I)

def main():
    files = sorted([*CAD.glob("*.STEP"), *CAD.glob("*.step"), *CAD.glob("*.STP"), *CAD.glob("*.stp")])
    if not files:
        raise SystemExit(f"No STEP files in {CAD}")
    lines = ["# STEP unit declaration audit", "",
        "This script reads declared units from STEP text. It does not infer units only from bounding-box sizes. The model author/exporter and dimensional context must still be confirmed before manufacturing.", ""]
    for path in files:
        text = path.read_text(errors="ignore")
        found = [name for name, rx in PATTERNS if rx.search(text)]
        schemas = [v.strip().replace("'", "") for v in SCHEMA_RE.findall(text)[:2]]
        lines.extend([
            f"## {path.name}",
            f"- File size: {path.stat().st_size:,} bytes",
            f"- Declared unit markers: {', '.join(found) if found else 'No recognized explicit unit marker found'}",
            f"- FILE_SCHEMA markers: {', '.join(schemas) if schemas else 'not parsed'}", ""
        ])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines))
    print(OUT.read_text())

if __name__ == "__main__":
    main()
