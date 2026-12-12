"""Check a published release the way an installed FarDesk checks it for an update.

    python check_update_files.py [--expect TAG]  # the live latest release on GitHub
    python check_update_files.py --dir DIR TAG   # files in DIR, as if published as release TAG

Repeats, step by step, what the patched RustDesk 1.5.5 updater does (common.rs,
updater/artifact.rs, update_metadata.rs): read fardesk-latest.json, accept only
this repository's release page and a version like v1.5.5-12, fetch the signed
file list, verify its Ed25519 signature with the public key built into the app,
pick the Windows x86_64 .exe, and check the download's size and SHA-256.
Exits non-zero, saying which rule failed, if the app would refuse the update.
"""
import base64
import hashlib
import json
import re
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HERE = Path(__file__).resolve().parent
brand = json.loads((HERE / "brand.json").read_text(encoding="utf-8"))
REPO = brand["github_repo"].strip()
OWNER, NAME = REPO.split("/")
CONTEXT = b"FarDesk update metadata v1\n"
LIMIT = 1024 * 1024


def fail(msg):
    sys.exit(f"UPDATE CHECK FAILED: {msg}")


def fetch(url, limit=None):
    req = urllib.request.Request(url, headers={"User-Agent": "FarDesk-update-check"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read() if limit is None else r.read(limit + 1)
    if limit is not None and len(data) > limit:
        fail(f"{url} is larger than {limit} bytes")
    return data


def release_id_from_update_url(url):
    p = urlsplit(url)
    if p.scheme != "https" or p.hostname != "github.com" or p.port or p.username or p.password:
        fail(f"not a plain https://github.com URL: {url}")
    if p.query or p.fragment:
        fail(f"URL has a query or fragment: {url}")
    segs = p.path.lstrip("/").split("/")
    if segs[-1:] == [""]:
        segs = segs[:-1]
    if len(segs) != 5 or segs[:4] != [OWNER, NAME, "releases", "tag"]:
        fail(f"not a release page of {REPO}: {url}")
    rid = segs[4]
    if not rid or rid in (".", "..") or any(c in rid for c in " /\\?#%"):
        fail(f"bad release id in {url}")
    return rid


def display_version(rid):
    v = rid[1:] if rid.startswith("v") else rid
    core, _, build = v.partition("-")
    build = build or "0"
    if not build.isdigit() or int(build) >= 2**32:
        fail(f"bad FarDesk build number in {rid}")
    segs = core.split(".")
    if len(segs) != 3 or any(not s.isdigit() or int(s) > 65535 for s in segs):
        fail(f"{rid} is not a version like v1.5.5-12")
    return v


def verify(metadata_bytes, sig_bytes, rid, version):
    sig = json.loads(sig_bytes)
    if sig.get("schema_version") != 1 or sig.get("algorithm") != "ed25519":
        fail("signature file has the wrong schema or algorithm")
    if sig.get("key_id") != brand["update_key_id"]:
        fail(f"signed with key {sig.get('key_id')!r}, the app trusts {brand['update_key_id']!r}")
    raw = base64.b64decode(sig["signature"], validate=True)
    if len(raw) != 64 or base64.b64encode(raw).decode() != sig["signature"]:
        fail("signature is not 64 bytes of canonical base64")
    key = Ed25519PublicKey.from_public_bytes(base64.b64decode(brand["update_public_key"]))
    try:
        key.verify(raw, CONTEXT + metadata_bytes)
    except InvalidSignature:
        fail("signature does not match the file list and the key built into the app")
    md = json.loads(metadata_bytes)
    checks = {
        "schema_version": 1, "app": "fardesk", "package_id": "fardesk",
        "signature_key_id": sig["key_id"], "version": version, "release_id": rid,
    }
    for k, want in checks.items():
        if md.get(k) != want:
            fail(f"file list {k} is {md.get(k)!r}, expected {want!r}")
    prefix = f"https://github.com/{REPO}/releases/download/{rid}/"
    for a in md["artifacts"]:
        if not re.fullmatch(r"[A-Za-z0-9._-]+", a["file_name"]) or a["file_name"] in (".", ".."):
            fail(f"bad file name {a['file_name']!r}")
    matches = [a for a in md["artifacts"]
               if (a["platform"], a["arch"], a["format"]) == ("windows", "x86_64", "exe")]
    if len(matches) != 1:
        fail(f"expected one windows/x86_64/exe entry, found {len(matches)}")
    a = matches[0]
    if not re.fullmatch(r"[0-9a-fA-F]{64}", a["sha256"]):
        fail("sha256 is not 64 hex digits")
    if a["url"] != prefix + a["file_name"]:
        fail(f"installer URL {a['url']} is outside {prefix}")
    return a


def main():
    args = sys.argv[1:]
    if args[:1] == ["--dir"]:
        d, rid = Path(args[1]), args[2]
        latest = json.loads((d / "fardesk-latest.json").read_bytes())
        get = lambda name, limit=None: (d / name).read_bytes()
    else:
        rid = args[1] if args[:1] == ["--expect"] else None
        url = f"https://github.com/{REPO}/releases/latest/download/fardesk-latest.json"
        for attempt in range(6):
            try:
                latest = json.loads(fetch(url, LIMIT))
                if rid is None or latest.get("url", "").endswith("/" + rid):
                    break
                raise ValueError(f"latest release is still {latest.get('url')}")
            except Exception as e:  # GitHub can take a moment to serve a new release as "latest"
                if attempt == 5:
                    fail(f"could not read {url} for {rid or 'the latest release'}: {e}")
                time.sleep(20)
    page_rid = release_id_from_update_url(latest["url"])
    if rid is not None and page_rid != rid:
        fail(f"fardesk-latest.json points at {page_rid}, expected {rid}")
    rid = page_rid
    version = display_version(rid)
    prefix = f"https://github.com/{REPO}/releases/download/{rid}/"
    if args[:1] != ["--dir"]:
        get = lambda name, limit=None: fetch(prefix + name, limit)
    artifact = verify(get("fardesk-update.json", LIMIT), get("fardesk-update.json.sig", LIMIT), rid, version)
    data = get(artifact["file_name"])
    if len(data) != artifact["size"]:
        fail(f"{artifact['file_name']} is {len(data)} bytes, the file list says {artifact['size']}")
    if hashlib.sha256(data).hexdigest() != artifact["sha256"].lower():
        fail(f"{artifact['file_name']} does not match its SHA-256")
    print(f"OK: {rid} ({version}) is a valid signed update; installer {artifact['file_name']} "
          f"({artifact['size']} bytes) matches.")


main()
