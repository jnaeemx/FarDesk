"""Move this repository to a newer RustDesk release, keeping everything FarDesk adds.

    python .github/fardesk/sync_rustdesk.py [TAG]

TAG defaults to RustDesk's latest stable release. When it is newer than the
RustDesk version here (Cargo.toml), this makes one commit whose tree is exactly
RustDesk's release, except that:
  * RustDesk's workflows go to .github/fardesk/upstream-workflows/ (inactive copies
    FarDesk's build reads), not .github/workflows/;
  * RustDesk's sponsor button, issue and pull-request templates and Dependabot
    settings are left out, since they would send FarDesk users to RustDesk;
  * FarDesk's own files are kept as they are: .github/workflows/, .github/fardesk/,
    docs/fardesk/ and README.md.
The libs/hbb_common submodule moves to the commit RustDesk's release uses.
It then checks that FarDesk's build settings and changes still apply, and stops
with an error if not, so nothing that would fail to build gets pushed.

Prints GitHub Actions outputs: changed, version, previous.
"""
import json
import os
import re
import subprocess
import sys
import urllib.request

import fardesk_patch as fp

UPSTREAM = "https://github.com/rustdesk/rustdesk"
UPSTREAM_REF = "refs/fardesk/upstream"
LEAVE_OUT = [".github/workflows", ".github/FUNDING.yml", ".github/ISSUE_TEMPLATE",
             ".github/pull_request_template.md", ".github/dependabot.yml", "README.md"]
KEEP = [".github/workflows", ".github/fardesk", "docs/fardesk", "README.md"]
REFERENCE_DIR = ".github/fardesk/upstream-workflows/"


def git(*args, input=None):
    r = subprocess.run(["git", *args], input=input, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed:\n{r.stderr}")
    return r.stdout


def version_tuple(v):
    return tuple(int(x) for x in v.split("."))


def latest_stable_tag():
    """RustDesk's latest stable release; if GitHub's API can't be reached, its highest X.Y.Z tag."""
    req = urllib.request.Request("https://api.github.com/repos/rustdesk/rustdesk/releases/latest",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "FarDesk-sync"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)["tag_name"]
    except Exception as e:
        print(f"GitHub API unavailable ({e}); reading RustDesk's tags instead")
    tags = [line.rsplit("/", 1)[1] for line in git("ls-remote", "--tags", "--refs", UPSTREAM).splitlines()]
    stable = [t for t in tags if re.fullmatch(r"\d+\.\d+\.\d+", t)]
    if not stable:
        sys.exit("found no RustDesk release tags")
    return max(stable, key=version_tuple)


def output(**kv):
    lines = "".join(f"{k}={v}\n" for k, v in kv.items())
    print(lines, end="")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(lines)


current = fp.cargo_version()
tag = (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].strip() else latest_stable_tag()).strip()
if not re.fullmatch(r"\d+\.\d+\.\d+", tag):
    sys.exit(f"{tag!r} is not a stable RustDesk release tag like 1.5.6")
if version_tuple(tag) <= version_tuple(current):
    print(f"Already on RustDesk {current}; latest stable is {tag}. Nothing to do.")
    output(changed="false", version=current, previous=current)
    sys.exit(0)

print(f"Moving from RustDesk {current} to {tag}")
git("fetch", "--quiet", "--depth", "1", UPSTREAM, f"+refs/tags/{tag}:{UPSTREAM_REF}")

# Start from RustDesk's tree, exactly as released.
git("read-tree", UPSTREAM_REF)
git("rm", "-r", "-q", "-f", "--cached", "--ignore-unmatch", "--", *LEAVE_OUT)

# FarDesk's own files, from the current commit (but not the old reference copies).
keep = []
for line in git("ls-tree", "-r", "HEAD", "--", *KEEP).splitlines():
    path = line.split("\t", 1)[1]
    if path.startswith(REFERENCE_DIR) and path.endswith(".yml"):
        continue
    keep.append(line)
# RustDesk's workflows, as inactive reference copies.
for line in git("ls-tree", UPSTREAM_REF, "--", ".github/workflows/").splitlines():
    meta, path = line.split("\t", 1)
    if meta.split()[1] == "blob" and path.endswith((".yml", ".yaml")):
        keep.append(f"{meta}\t{REFERENCE_DIR}{path.rsplit('/', 1)[1]}")
git("update-index", "--add", "--index-info", input="".join(l + "\n" for l in keep))

if not git("diff", "--cached", "--name-only", "HEAD"):
    sys.exit("The new tree is identical to the current one; nothing to commit")
upstream_sha = git("rev-parse", UPSTREAM_REF).strip()
git("-c", "user.name=FarDesk updater", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
    "commit", "-q", "-m", f"Update to RustDesk {tag}\n\nSource of rustdesk/rustdesk {tag} ({upstream_sha[:7]}); "
    f"FarDesk's own files are unchanged. Made by .github/fardesk/sync_rustdesk.py.")
git("reset", "-q", "--hard", "HEAD")
git("clean", "-fdxq")

# Check that the build settings and FarDesk's changes still apply. They edit the
# working tree only; the commit above is what gets pushed.
git("submodule", "update", "--init", "--depth", "1", "libs/hbb_common")
for script in ["read_upstream_config.py", "apply_branding.py", "apply_updates.py"]:
    r = subprocess.run([sys.executable, f".github/fardesk/{script}"], capture_output=True, text=True)
    print(r.stdout, end="")
    if r.returncode != 0:
        sys.exit(f"{script} no longer fits RustDesk {tag}:\n{r.stderr}{r.stdout}")
git("reset", "-q", "--hard", "HEAD")
git("submodule", "foreach", "--quiet", "git reset -q --hard")
git("clean", "-fdxq")

output(changed="true", version=tag, previous=current)
