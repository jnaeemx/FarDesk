"""Make FarDesk update itself from FarDesk's own GitHub Releases.

Run from the repository root after apply_branding.py:

    FARDESK_BUILD=12 python .github/fardesk/apply_updates.py

RustDesk 1.5.5 already has a careful updater. Once a day (and when you click
"Update"), it reads where the newest release is, downloads that release's file
list, checks the list's Ed25519 signature against a key built into the app,
downloads the installer, checks its size and SHA-256, and installs it only when
no remote session is active. For apps that are not called RustDesk it is
switched off, and every address in it points at rustdesk/rustdesk.

This script points it at FarDesk instead:
  * newest release: https://github.com/<repo>/releases/latest/download/fardesk-latest.json
  * file list:      fardesk-update.json and fardesk-update.json.sig in that release
  * signing key:    update_public_key in brand.json (private half: FARDESK_UPDATE_KEY secret)
  * versions:       "<RustDesk version>-<FarDesk build>", e.g. 1.5.5-12, so a new
                    FarDesk build of the same RustDesk version still counts as newer
and turns the update check, the "Auto update" setting (on by default) and the
"new version" banner on for FarDesk. make_update_files.py writes the matching
files when a release is published.
"""
import base64
import re
import sys

import fardesk_patch as fp

brand = fp.load_brand()
REPO = brand["github_repo"].strip()
KEY_ID = brand["update_key_id"].strip()
PUBLIC_KEY = brand["update_public_key"].strip()
BUILD = fp.build_number()
VERSION = f"{fp.cargo_version()}-{BUILD}"

if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", REPO):
    sys.exit(f"github_repo {REPO!r} should look like owner/name")
OWNER, NAME = REPO.split("/")
if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", KEY_ID):
    sys.exit(f"update_key_id {KEY_ID!r}: letters, digits, '.', '_' and '-' only")
try:
    key_bytes = base64.b64decode(PUBLIC_KEY, validate=True)
except ValueError:
    key_bytes = b""
if len(key_bytes) != 32:
    sys.exit("update_public_key must be a base64 Ed25519 public key (32 bytes)")
key_array = ", ".join(str(b) for b in key_bytes)

changed = []


def edit(rel, pairs):
    fp.edit(rel, pairs, changed)


def edit_re(rel, pattern, repl, count=1):
    fp.edit_re(rel, pattern, repl, count, changed)


# 1. Where to look for the newest release: a small JSON file in the latest
#    release, {"url": "https://github.com/<repo>/releases/tag/<tag>"}, fetched
#    with a plain GET (RustDesk's own address takes a POST with device details).
edit("libs/hbb_common/src/lib.rs", [
    ('    const URL: &str = "https://api.rustdesk.com/version/latest";',
     f'    const URL: &str = "https://github.com/{REPO}/releases/latest/download/fardesk-latest.json";'),
])
edit("src/common.rs", [
    ("    let (request, url) =\n", "    let (_request, url) =\n"),
    ("client.post(&url).json(&request).send().await", "client.get(&url).send().await", 2),
])

# 2. Check for updates even though the app is not called RustDesk.
edit("src/common.rs", [
    ("pub fn check_software_update() {\n    if is_custom_client() {\n        return;\n    }\n",
     "pub fn check_software_update() {\n"),
])

# 3. Accept only FarDesk's release pages, with tags like v1.5.5-12.
edit("src/common.rs", [
    ('["rustdesk", "rustdesk", "releases", "tag", release_id] => *release_id,',
     f'["{OWNER}", "{NAME}", "releases", "tag", release_id] => *release_id,'),
    ('["rustdesk", "rustdesk", "releases", "tag", release_id, ""] => *release_id,',
     f'["{OWNER}", "{NAME}", "releases", "tag", release_id, ""] => *release_id,'),
    ("    let segments = display_version.split('.').collect::<Vec<_>>();\n",
     "    let (display_core, fardesk_build) = display_version\n"
     "        .split_once('-')\n"
     "        .unwrap_or((display_version, \"0\"));\n"
     "    if fardesk_build.is_empty()\n"
     "        || !fardesk_build.chars().all(|c| c.is_ascii_digit())\n"
     "        || fardesk_build.parse::<u32>().is_err()\n"
     "    {\n"
     "        bail!(\"Release id has an invalid FarDesk build number: {}\", release_id);\n"
     "    }\n"
     "    let segments = display_core.split('.').collect::<Vec<_>>();\n"),
])

# 4. Compare (RustDesk version, FarDesk build) rather than the RustDesk version
#    alone. crate::VERSION stays RustDesk's, because peers use it to agree on features.
edit("src/common.rs", [
    ("    if get_version_number(&latest_release_version) > get_version_number(crate::VERSION) {",
     "    if fardesk_is_newer(&latest_release_version) {"),
    ("fn process_software_update_check_response(",
     f'''/// FarDesk's own version: RustDesk's version, then FarDesk's build number.
pub const FARDESK_VERSION: &str = "{VERSION}";

fn fardesk_version_key(version: &str) -> Option<(Vec<u32>, u32)> {{
    let version = version.strip_prefix('v').unwrap_or(version);
    let (core, build) = version.split_once('-').unwrap_or((version, "0"));
    let core = core
        .split('.')
        .map(|part| part.parse::<u32>().ok())
        .collect::<Option<Vec<_>>>()?;
    Some((core, build.parse::<u32>().ok()?))
}}

fn fardesk_is_newer(latest: &str) -> bool {{
    match (fardesk_version_key(latest), fardesk_version_key(FARDESK_VERSION)) {{
        (Some(latest), Some(current)) => latest > current,
        _ => false,
    }}
}}

fn process_software_update_check_response('''),
])

# 5. Download the signed file list and installers only from FarDesk's releases.
edit("src/updater/artifact.rs", [
    ('format!("https://github.com/rustdesk/rustdesk/releases/download/{release_id}/");',
     f'format!("https://github.com/{REPO}/releases/download/{{release_id}}/");'),
    ('let metadata_url = format!("{expected_artifact_url_prefix}rustdesk-update.json");',
     'let metadata_url = format!("{expected_artifact_url_prefix}fardesk-update.json");'),
    ('    if owner != "rustdesk"\n        || repo != "rustdesk"\n',
     f'    if owner != "{OWNER}"\n        || repo != "{NAME}"\n'),
])

# 6. Trust only FarDesk's signing key, under FarDesk's own names.
edit("src/update_metadata.rs", [
    ('const UPDATE_METADATA_SIGNATURE_CONTEXT: &[u8] = b"RustDesk update metadata v1\\n";',
     'const UPDATE_METADATA_SIGNATURE_CONTEXT: &[u8] = b"FarDesk update metadata v1\\n";'),
    ('const UPDATE_APP: &str = "rustdesk";', 'const UPDATE_APP: &str = "fardesk";'),
    ('pub(crate) const PUBLIC_UPDATE_PACKAGE_ID: &str = "rustdesk";',
     'pub(crate) const PUBLIC_UPDATE_PACKAGE_ID: &str = "fardesk";'),
])
edit_re("src/update_metadata.rs",
        r"(?s)const TRUSTED_UPDATE_KEYS: &\[TrustedUpdateKey\] = &\[TrustedUpdateKey \{.*?\}\];",
        f"""const TRUSTED_UPDATE_KEYS: &[TrustedUpdateKey] = &[TrustedUpdateKey {{
    key_id: "{KEY_ID}",
    algorithm: SIGNATURE_ALGORITHM,
    public_key: [{key_array}],
}}];""")

# 7. "Auto update" on by default; people can still turn it off in Settings.
edit("libs/hbb_common/src/config.rs", [
    ("    pub static ref DEFAULT_SETTINGS: RwLock<HashMap<String, String>> = Default::default();",
     "    pub static ref DEFAULT_SETTINGS: RwLock<HashMap<String, String>> = RwLock::new(HashMap::from([\n"
     "        (\"allow-auto-update\".to_owned(), \"Y\".to_owned()),\n"
     "    ]));"),
])

# 8. The UI: check at startup, show the "new version" card and the setting,
#    link to FarDesk's releases, and show the build number in About.
edit("flutter/lib/common.dart", [
    ("void checkUpdate() {\n  if (!isWeb) {\n    if (!bind.isCustomClient()) {",
     "void checkUpdate() {\n  if (!isWeb) {\n    if (true) {"),
])
edit("flutter/lib/desktop/pages/desktop_home_page.dart", [
    ("    if (!bind.isCustomClient() &&\n        updateUrl.isNotEmpty &&\n        !isCardClosed &&\n"
     "        bind.mainUriPrefixSync().contains('rustdesk')) {",
     "    if (updateUrl.isNotEmpty && !isCardClosed) {"),
    ("Uri.parse('https://rustdesk.com/download')", f"Uri.parse('https://github.com/{REPO}/releases/latest')"),
    ("'https://github.com/rustdesk/rustdesk/releases/tag/${bind.mainGetNewVersion()}'",
     f"'https://github.com/{REPO}/releases/tag/${{bind.mainGetNewVersion()}}'"),
])
edit("flutter/lib/desktop/pages/desktop_setting_page.dart", [
    ("      if (!isWeb && !bind.isCustomClient())\n        _OptionCheckBox(\n          context,\n"
     "          'Check for software update on startup',",
     "      if (!isWeb)\n        _OptionCheckBox(\n          context,\n"
     "          'Check for software update on startup',"),
    ("child: Text('${translate('Version')}: $version')",
     f"child: Text('${{translate('Version')}}: $version (build {BUILD})')"),
])

print(f"Updates from github.com/{REPO}, version {VERSION}, key {KEY_ID}: {len(set(changed))} files changed")
