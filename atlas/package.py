"""Build local artifacts from a clean checkout."""

import hashlib
import os
import subprocess
import zipfile
from pathlib import Path


def run(*args):
    return subprocess.check_output(args, text=True, timeout=150).strip()


if run("git", "status", "--porcelain"):
    raise SystemExit("Commit or set aside changes first.")
out = Path("release")
out.mkdir(exist_ok=True)
prefix = "atlas-" + run("git", "rev-parse", "--short", "HEAD")
source = out / (prefix + "-source.zip")
web = out / (prefix + "-web.zip")
collector = out / (prefix + "-collector" + (".exe" if os.name == "nt" else ""))
run("git", "archive", "--format=zip", "-o", str(source), "HEAD")
run("go", "build", "-trimpath", "-o", str(collector), "./collector")
if not Path("dist/index.html").is_file():
    raise SystemExit("Build the console first")
with zipfile.ZipFile(web, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(Path("dist").rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to("dist"))
sums = []
for item in (source, web, collector):
    with item.open("rb") as f:
        sums.append(hashlib.file_digest(f, "sha256").hexdigest() + "  " + item.name)
(out / "SHA256SUMS").write_text("\n".join(sums) + "\n", newline="\n")
print("\n".join(sums))
