"""Print the build settings FarDesk's workflow needs, as GitHub Actions outputs.

They are read from RustDesk's own build workflow and Cargo.toml, so when the
RustDesk source here is updated, FarDesk builds with the same Flutter, Rust and vcpkg
versions and checks downloads against the same hashes, with nothing to update.
"""
import json
import re
import sys
from pathlib import Path

wf = Path(".github/workflows/flutter-build.yml").read_text(encoding="utf-8")
cargo = Path("Cargo.toml").read_text(encoding="utf-8")
brand = json.loads(Path(".github/fardesk/brand.json").read_text(encoding="utf-8"))


def env(key):
    m = re.search(rf'^\s+{key}:\s*"([^"]+)"', wf, re.M)
    if not m:
        sys.exit(f"{key} not found in flutter-build.yml; RustDesk changed its workflow")
    return m.group(1)


def sha_after(filename):
    m = re.search(re.escape(filename) + r"[^\n]*?-ne '([0-9a-fA-F]{64})'", wf)
    if not m:
        sys.exit(f"SHA-256 for {filename} not found in flutter-build.yml; RustDesk changed its workflow")
    return m.group(1)


def assigned_sha(var):
    m = re.search(rf"\${var} = '([0-9a-fA-F]{{64}})'", wf)
    if not m:
        sys.exit(f"${var} not found in flutter-build.yml; RustDesk changed its workflow")
    return m.group(1)


version = re.search(r'^version = "([^"]+)"', cargo, re.M).group(1)
out = {
    "version": version,
    "name": brand["app_name"],
    "has_server": "true" if brand.get("id_server", "").strip() else "false",
    "flutter": env("FLUTTER_VERSION"),
    "llvm": env("LLVM_VERSION"),
    "rust": env("SCITER_RUST_VERSION"),
    "vcpkg": env("VCPKG_COMMIT_ID"),
    "engine_sha": sha_after("windows-x64-release.zip"),
    "usbmmidd_sha": sha_after("usbmmidd_v2.zip"),
    "driver_sha": assigned_sha("checksum_driver"),
    "adapter_sha": assigned_sha("checksum_adapter"),
}
for k, v in out.items():
    print(f"{k}={v}")
