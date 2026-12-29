"""Install the verified OPA release for x64 Windows or Linux."""

import hashlib
import os
import sys
import urllib.request
from pathlib import Path

if sys.platform == "win32":
    asset = "opa_windows_amd64.exe"
    checksum = "9c047d572dceebaf54c540c16ddf8c811504b9d511b6ce00287ae8933508aa56"
else:
    asset = "opa_linux_amd64_static"
    checksum = "2c0ccdbbe0b8e2a5d12d9c42d92f1f34f494ffb32d1f3c4ddc36101be637d66f"
path = Path(".local") / ("opa.exe" if os.name == "nt" else "opa")
path.parent.mkdir(exist_ok=True)
if (
    not path.exists()
    or hashlib.file_digest(path.open("rb"), "sha256").hexdigest() != checksum
):
    with urllib.request.urlopen(
        "https://github.com/open-policy-agent/opa/releases/download/v1.4.2/" + asset,
        timeout=60,
    ) as response:
        data = response.read(120_000_000)
    if hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError("Unexpected OPA checksum")
    path.write_bytes(data)
    path.chmod(0o755)
