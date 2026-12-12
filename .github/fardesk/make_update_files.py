"""Write the files FarDesk's updater reads from a release, signed with FARDESK_UPDATE_KEY.

    FARDESK_UPDATE_KEY=... python make_update_files.py DIST_DIR VERSION BUILD

DIST_DIR holds this build's installers (<App>-<version>-<build>-x64.exe and .msi).
Writes into DIST_DIR:
  fardesk-update.json      what the release contains: file names, sizes, SHA-256
  fardesk-update.json.sig  Ed25519 signature of that file (format of RustDesk 1.5.5's updater)
  fardesk-latest.json      {"url": <this release's page>}; the app fetches it from
                           /releases/latest/download/ to learn which release is newest
  SHA256SUMS.txt           checksums for people downloading by hand

Without FARDESK_UPDATE_KEY only SHA256SUMS.txt is written, and installed copies
won't see this release as an update. With a key that does not match
update_public_key in brand.json it stops, so a wrong secret can't publish an
update the app would refuse.
"""
import base64
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
brand = json.loads((HERE / "brand.json").read_text(encoding="utf-8"))
SIGNATURE_CONTEXT = b"FarDesk update metadata v1\n"  # must match apply_updates.py

dist = Path(sys.argv[1])
version, build = sys.argv[2], sys.argv[3]
repo = brand["github_repo"].strip()
app = brand["app_name"].strip()
key_id = brand["update_key_id"].strip()
release_id = f"v{version}-{build}"
display_version = f"{version}-{build}"
prefix = f"https://github.com/{repo}/releases/download/{release_id}/"


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


installers = {
    "exe": dist / f"{app}-{version}-{build}-x64.exe",
    "msi": dist / f"{app}-{version}-{build}-x64.msi",
}
for kind, path in installers.items():
    if not path.is_file():
        sys.exit(f"missing {kind} installer: {path}")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", path.name):
        sys.exit(f"installer name {path.name!r} has characters the updater rejects")

(dist / "SHA256SUMS.txt").write_text(
    "".join(f"{sha256(p)}  {p.name}\n" for p in installers.values()), encoding="utf-8")

secret = os.environ.get("FARDESK_UPDATE_KEY", "").strip()
if not secret:
    print("::warning::FARDESK_UPDATE_KEY is not set, so this release has no update files "
          "and installed copies won't update to it. See 'Updates' in README.md")
    sys.exit(0)

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization

try:
    seed = base64.b64decode(secret, validate=True)
except ValueError:
    seed = b""
if len(seed) != 32:
    sys.exit("FARDESK_UPDATE_KEY is not a valid key: copy the 44-character line from "
             "FarDesk-update-signing-key.txt exactly")
private_key = Ed25519PrivateKey.from_private_bytes(seed)
public_raw = private_key.public_key().public_bytes(
    serialization.Encoding.Raw, serialization.PublicFormat.Raw)
if base64.b64encode(public_raw).decode() != brand["update_public_key"].strip():
    sys.exit("FARDESK_UPDATE_KEY does not match update_public_key in brand.json, "
             "so the app would reject this release. Check that the right key was saved as the secret.")

metadata = {
    "schema_version": 1,
    "app": "fardesk",
    "package_id": "fardesk",
    "version": display_version,
    "release_id": release_id,
    "published_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "signature_key_id": key_id,
    "artifacts": [
        {
            "platform": "windows",
            "arch": "x86_64",
            "format": kind,
            "url": prefix + path.name,
            "file_name": path.name,
            "size": path.stat().st_size,
            "sha256": sha256(path),
        }
        for kind, path in installers.items()
    ],
}
metadata_bytes = (json.dumps(metadata, indent=2) + "\n").encode("utf-8")
signature = private_key.sign(SIGNATURE_CONTEXT + metadata_bytes)
Ed25519PublicKey.from_public_bytes(public_raw).verify(signature, SIGNATURE_CONTEXT + metadata_bytes)

(dist / "fardesk-update.json").write_bytes(metadata_bytes)
(dist / "fardesk-update.json.sig").write_text(json.dumps({
    "schema_version": 1,
    "algorithm": "ed25519",
    "key_id": key_id,
    "signature": base64.b64encode(signature).decode(),
}, indent=2) + "\n", encoding="utf-8")
(dist / "fardesk-latest.json").write_text(
    json.dumps({"url": f"https://github.com/{repo}/releases/tag/{release_id}"}) + "\n", encoding="utf-8")
print(f"Signed update files for {release_id} with key {key_id}")
