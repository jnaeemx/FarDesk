"""Print the shell script of one step of a RustDesk workflow, ready to run.

    python upstream_step.py WORKFLOW STEP_NAME [MATRIX_KEY=VALUE] | bash -e

FarDesk's build runs some of RustDesk's own build commands (generating the
Flutter-Rust bridge) straight from RustDesk's workflow file, so when RustDesk
changes those commands in a new release, FarDesk follows without edits.
`${{ env.X }}` is filled from the workflow's env, and `${{ matrix.job.X }}` from
the matrix entry with MATRIX_KEY=VALUE. Any other `${{ }}` expression stops the
build, because it would need GitHub to fill it in.
"""
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
workflow_file, step_name = sys.argv[1], sys.argv[2]
selector = sys.argv[3] if len(sys.argv) > 3 else None

wf = yaml.safe_load((HERE / "upstream-workflows" / workflow_file).read_text(encoding="utf-8"))
env = {k: str(v) for k, v in (wf.get("env") or {}).items()}

found = []
for job in wf["jobs"].values():
    for step in job.get("steps", []):
        if step.get("name") == step_name and "run" in step:
            found.append((job, step))
if len(found) != 1:
    sys.exit(f"{workflow_file}: expected one step named {step_name!r} with a script, found {len(found)}")
job, step = found[0]

matrix = {}
if selector:
    key, _, value = selector.partition("=")
    entries = [e for e in job.get("strategy", {}).get("matrix", {}).get("job", []) if str(e.get(key)) == value]
    if len(entries) != 1:
        sys.exit(f"{workflow_file}: expected one matrix entry with {key}={value}, found {len(entries)}")
    matrix = {k: str(v) for k, v in entries[0].items()}
env.update({k: str(v) for k, v in (job.get("env") or {}).items()})
env.update({k: str(v) for k, v in (step.get("env") or {}).items()})


def fill(m):
    scope, name = m.group(1), m.group(2)
    table = env if scope == "env" else matrix
    if name not in table:
        sys.exit(f"{workflow_file} / {step_name}: no value for ${{{{ {scope}.{name} }}}}")
    return table[name]


script = re.sub(r"\$\{\{\s*(env|matrix\.job)\.([A-Za-z0-9_-]+)\s*\}\}", fill, step["run"])
if "${{" in script:
    sys.exit(f"{workflow_file} / {step_name}: uses a GitHub expression FarDesk can't fill in:\n{script}")
print(script)
