"""Shared helpers for FarDesk's build-time changes to the RustDesk source.

Every change must match its target text exactly the expected number of times.
If RustDesk changes one of those lines in a new release, the build stops with a
message naming the file and the text, instead of shipping a half-changed app.
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent


def load_brand():
    return json.loads((HERE / "brand.json").read_text(encoding="utf-8"))


def build_number():
    """FarDesk's build number: the GitHub Actions run number, or 0 for local runs."""
    value = os.environ.get("FARDESK_BUILD", "0").strip() or "0"
    if not value.isdigit():
        sys.exit(f"FARDESK_BUILD must be a whole number, got {value!r}")
    return int(value)


def cargo_version():
    m = re.search(r'^version = "([^"]+)"', (ROOT / "Cargo.toml").read_text(encoding="utf-8"), re.M)
    if not m:
        sys.exit("Cargo.toml: version not found")
    return m.group(1)


def _fail(rel, what, expected, found):
    sys.exit(f"{rel}: expected {expected} of {what}, found {found}. "
             "RustDesk changed this file upstream; update the FarDesk script that edits it.")


def edit(rel, pairs, changed=None):
    """Replace each (old, new[, count]) in a file; old must occur exactly `count` times."""
    path = ROOT / rel
    text = path.read_text(encoding="utf-8")
    for pair in pairs:
        old, new = pair[0], pair[1]
        count = pair[2] if len(pair) > 2 else 1
        found = text.count(old)
        if found != count:
            _fail(rel, repr(old[:120]), count, found)
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    if changed is not None:
        changed.append(rel)


def edit_re(rel, pattern, repl, count=1, changed=None):
    path = ROOT / rel
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(pattern, repl, text)
    if n != count:
        _fail(rel, f"/{pattern[:120]}/", count, n)
    path.write_text(new, encoding="utf-8")
    if changed is not None:
        changed.append(rel)
