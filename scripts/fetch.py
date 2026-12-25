"""Fetch only missing, hash-verified input files. No API credentials required."""
import hashlib
import json
from pathlib import Path
import urllib.request

DATA = Path(__file__).resolve().parents[1] / "data"
MANIFEST = json.loads((DATA / "sources.json").read_text())
BASE = "https://raw.githubusercontent.com/JinHongDu-Lab/DIAL/" + MANIFEST["revision"] + "/data/"
RAW = DATA / "raw"
RAW.mkdir(exist_ok=True)
for path, digest in MANIFEST["files"].items():
    destination = RAW / (path.split("/")[0] + "_" + path.split("/")[-1])
    if destination.exists():
        payload = destination.read_bytes()
    else:
        with urllib.request.urlopen(BASE + path, timeout=30) as response:
            payload = response.read(2_400_001)
    if hashlib.sha256(payload).hexdigest() != digest:
        raise ValueError(f"{path} failed the pinned SHA-256 check")
    if not destination.exists():
        destination.write_bytes(payload)
    print("Verified", path, len(payload), "bytes")
