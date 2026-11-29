#!/usr/bin/env python3
"""Add packages (and the packages they depend on) from an OFFICIAL Pyodide release to a hosted folder, and register them in its pyodide-lock.json.

Usage: add-official-package.py <extracted pyodide release dir, the folder that holds pyodide-lock.json> <hosted folder, for example v314.0.7> <package> [<package> ...]
Example: add-official-package.py /tmp/x/pyodide v314.0.7 pyarrow polars duckdb

For the browser to find them, the entries of the release's lock file are copied unchanged (file name, sha256, imports, depends) and the wheel files are copied
unchanged (their license files stay inside them). A package that is already in the hosted lock file is left as it is. Use `build-subset.py` to create a folder;
use this script to add to it later (it does not remove anything). The release must be the same Pyodide version as the hosted folder (same ABI).
"""
import hashlib, json, shutil, sys
from pathlib import Path

if len(sys.argv) < 4:
    sys.exit(__doc__)
src = Path(sys.argv[1])
folder = Path(__file__).resolve().parent.parent / sys.argv[2]
wanted = sys.argv[3:]
release = json.loads((src / "pyodide-lock.json").read_text())
hosted_path = folder / "pyodide-lock.json"
hosted = json.loads(hosted_path.read_text())
if release["info"]["abi_version"] != hosted["info"]["abi_version"] or release["info"]["python"] != hosted["info"]["python"]:
    sys.exit(f"The release ({release['info']}) does not match the hosted folder ({hosted['info']}).")

keep, stack = [], list(wanted)
while stack:
    name = stack.pop()
    if name in keep or name in hosted["packages"]:
        continue
    if name not in release["packages"]:
        sys.exit(f"{name} is not in the release.")
    keep.append(name)
    stack += release["packages"][name]["depends"]

for name in sorted(keep):
    entry = release["packages"][name]
    wheel = src / entry["file_name"]
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    if digest != entry["sha256"]:
        sys.exit(f"{wheel.name}: sha256 {digest} differs from the lock file {entry['sha256']}")
    shutil.copy2(wheel, folder / entry["file_name"])
    hosted["packages"][name] = entry
    print(f"{folder.name}: added {entry['file_name']} ({wheel.stat().st_size} bytes), depends {entry['depends']}, imports {entry.get('imports')}")
hosted["packages"] = dict(sorted(hosted["packages"].items()))
hosted_path.write_text(json.dumps(hosted, separators=(",", ":")))
