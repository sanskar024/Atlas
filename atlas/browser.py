import os
import secrets
import shutil
import subprocess
import uuid

os.environ["ATLAS_SCHEMA"] = "atlas_" + uuid.uuid4().hex
os.environ["ATLAS_KEY"] = secrets.token_hex(32)
from atlas.db import connect, schema
from atlas.demo import seed, token

try:
    seed()
    for role in ("operator", "reviewer"):
        os.environ[role.upper()] = token("north", role)
    subprocess.run([shutil.which("npm"), "test"], check=True, timeout=125)
finally:
    with connect() as c:
        c.execute(f"drop schema {schema()} cascade")
