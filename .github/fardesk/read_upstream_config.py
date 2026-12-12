"""Print the build settings FarDesk's workflow needs, as GitHub Actions outputs.

They are read from RustDesk's own workflows (kept in .github/fardesk/upstream-workflows)
and Cargo.toml, so when the RustDesk source here is updated, FarDesk builds with
the same Flutter, Rust and vcpkg versions and checks downloads against the same
hashes, with nothing to update by hand.
"""
import json
import os
import re
import sys
from pathlib import Path

import yaml

UP = Path(".github/fardesk/upstream-workflows")
wf = (UP / "flutter-build.yml").read_text(encoding="utf-8")
bridge = yaml.safe_load((UP / "bridge.yml").read_text(encoding="utf-8"))
topmost = (UP / "third-party-RustDeskTempTopMostWindow.yml").read_text(encoding="utf-8")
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


def bridge_matrix(artifact):
    for job in bridge["jobs"].values():
        for entry in job.get("strategy", {}).get("matrix", {}).get("job", []):
            if entry.get("artifact-name") == artifact:
                return entry
    sys.exit(f"bridge.yml has no matrix entry for {artifact}; RustDesk changed its workflow")


m = re.search(r"git checkout ([0-9a-f]{40})", topmost)
if not m:
    sys.exit("pinned commit not found in third-party-RustDeskTempTopMostWindow.yml")
topmost_commit = m.group(1)

version = re.search(r'^version = "([^"]+)"', cargo, re.M).group(1)
build = os.environ.get("FARDESK_BUILD", "0")
out = {
    "version": version,
    "build": build,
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
    "bridge_flutter": str(bridge_matrix("bridge-artifact")["flutter-version"]),
    "bridge_rust": str(bridge["env"]["RUST_VERSION"]),
    "bridge_tools": f'{bridge["env"]["CARGO_EXPAND_VERSION"]}-{bridge["env"]["FLUTTER_RUST_BRIDGE_VERSION"]}',
    "topmost_commit": topmost_commit,
}
for k, v in out.items():
    print(f"{k}={v}")
