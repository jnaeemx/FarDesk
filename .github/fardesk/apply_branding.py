"""Turn a RustDesk checkout into FarDesk.

Run from the repository root, after the submodules are checked out:

    python .github/fardesk/apply_branding.py

Everything FarDesk changes is done here, at build time, from brand.json and the
icons in this folder. The RustDesk source files in the repository stay exactly as
RustDesk released them, so moving to a newer RustDesk is a plain copy.

Every replacement must match exactly once (or the number given). If RustDesk
changes one of these lines upstream, the build stops here with a clear message
instead of quietly shipping a half-branded app.
"""
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
brand = json.loads((HERE / "brand.json").read_text(encoding="utf-8"))

NAME = brand["app_name"].strip()
PUBLISHER = brand["publisher"].strip()
DESCRIPTION = brand["description"].strip()
WEBSITE = brand["website"].strip()
PRIVACY = brand["privacy_url"].strip()
ID_SERVER = brand.get("id_server", "").strip()
PUBLIC_KEY = brand.get("public_key", "").strip()
API_SERVER = brand.get("api_server", "").strip()
YEAR = date.today().year

if not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{1,30}", NAME):
    sys.exit(f"app_name {NAME!r}: use letters, digits and hyphens only (it becomes the .exe and service name)")
if NAME.lower() == "rustdesk" or "rustdesk" in NAME.lower():
    sys.exit("app_name must not contain 'RustDesk'")
if bool(ID_SERVER) != bool(PUBLIC_KEY):
    sys.exit("Set both id_server and public_key in brand.json, or leave both empty")
if PUBLIC_KEY and not re.fullmatch(r"[A-Za-z0-9+/]{43}=", PUBLIC_KEY):
    sys.exit("public_key does not look like a RustDesk server key (44 characters ending in '=')")
if ID_SERVER and not re.fullmatch(r"[A-Za-z0-9.\-:\[\]]+", ID_SERVER):
    sys.exit("id_server should be a domain name or IP address, with an optional :port")

changed = []


def edit(rel, pairs):
    """Replace each (old, new[, count]) in a file; old must occur exactly `count` times."""
    path = ROOT / rel
    text = path.read_text(encoding="utf-8")
    for pair in pairs:
        old, new = pair[0], pair[1]
        count = pair[2] if len(pair) > 2 else 1
        found = text.count(old)
        if found != count:
            sys.exit(f"{rel}: expected {count} of {old!r}, found {found}. "
                     "RustDesk changed this file upstream; update apply_branding.py.")
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    changed.append(rel)


def edit_re(rel, pattern, repl, count=1):
    path = ROOT / rel
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(pattern, repl, text)
    if n != count:
        sys.exit(f"{rel}: expected {count} match of /{pattern}/, found {n}. "
                 "RustDesk changed this file upstream; update apply_branding.py.")
    path.write_text(new, encoding="utf-8")
    changed.append(rel)


# 1. App name. Everything else (window titles, the Windows service, registry keys,
#    settings folder, the fardesk:// link scheme, translated text) follows from it.
edit("libs/hbb_common/src/config.rs", [
    ('RwLock::new("RustDesk".to_owned());', f'RwLock::new("{NAME}".to_owned());'),
])

# 2. Own ID/relay server and its public key.
if ID_SERVER:
    edit_re("libs/hbb_common/src/config.rs",
            r'pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[[^\]]*\];',
            f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{ID_SERVER}"];')
    edit_re("libs/hbb_common/src/config.rs",
            r'pub const RS_PUB_KEY: &str = "[^"]*";',
            f'pub const RS_PUB_KEY: &str = "{PUBLIC_KEY}";')
    # Without this, account and address-book requests would still go to RustDesk's
    # own web server. The free server has no web API, so they simply stay off.
    api = API_SERVER or f"http://{ID_SERVER.split(':')[0]}:21114"
    edit("src/common.rs", [('    "https://admin.rustdesk.com".to_owned()\n', f'    "{api}".to_owned()\n')])
    print(f"server: {ID_SERVER}  key: {PUBLIC_KEY[:6]}...  api: {api}")
else:
    print("server: none set in brand.json, using RustDesk's public test servers")

# 3. Windows file details (right-click the .exe > Properties > Details).
copyright_line = f"Copyright © {YEAR} {PUBLISHER}. Based on RustDesk, © Purslane Tech Pte. Ltd. AGPL-3.0."
for rel in ["Cargo.toml", "libs/portable/Cargo.toml"]:
    edit(rel, [
        ('description = "RustDesk Remote Desktop"', f'description = "{DESCRIPTION}"'),
        ('ProductName = "RustDesk"', f'ProductName = "{NAME}"'),
        ('FileDescription = "RustDesk Remote Desktop"', f'FileDescription = "{DESCRIPTION}"'),
        ('OriginalFilename = "rustdesk.exe"', f'OriginalFilename = "{NAME}.exe"'),
    ])
    edit_re(rel, r'LegalCopyright = "[^"]*"', f'LegalCopyright = "{copyright_line}"')

edit("flutter/windows/runner/Runner.rc", [
    ('"Purslane Tech Pte. Ltd."', f'"{PUBLISHER}"'),
    ('"RustDesk Remote Desktop"', f'"{DESCRIPTION}"'),
    ('VALUE "InternalName", "rustdesk"', f'VALUE "InternalName", "{NAME.lower()}"'),
    ('"rustdesk.exe"', f'"{NAME}.exe"'),
    ('VALUE "ProductName", "RustDesk"', f'VALUE "ProductName", "{NAME}"'),
])
edit_re("flutter/windows/runner/Runner.rc", r'VALUE "LegalCopyright", "[^"]*"',
        f'VALUE "LegalCopyright", "{copyright_line}"')

# 4. The single-file .exe unpacks into a folder named after the app.
edit("libs/portable/src/main.rs", [
    ('const APP_PREFIX: &str = "rustdesk";', f'const APP_PREFIX: &str = "{NAME.lower()}";'),
])

# 5. Text in the Flutter UI that does not come from the translation files.
edit("flutter/lib/desktop/widgets/tabbar_widget.dart", [
    ('child: const Text(\n                              "RustDesk",',
     'child: Text(\n                              bind.mainGetAppNameSync(),'),
])
dart_settings = "flutter/lib/desktop/pages/desktop_setting_page.dart"
edit(dart_settings, [
    ("launchUrlString('https://rustdesk.com/privacy.html');", f"launchUrlString('{PRIVACY}');"),
    ("launchUrlString('https://rustdesk.com');", f"launchUrlString('{WEBSITE}');"),
    ("'Copyright © ${DateTime.now().toString().substring(0, 4)} Purslane Tech Pte. Ltd.\\n$license'",
     f"'Copyright © ${{DateTime.now().toString().substring(0, 4)}} {PUBLISHER}\\n"
     f"Based on RustDesk, © Purslane Tech Pte. Ltd., used under the AGPL-3.0.\\n"
     f"Source code: {WEBSITE}\\n$license'"),
])
edit("flutter/lib/desktop/pages/install_page.dart", [
    ("'https://rustdesk.com/privacy.html'", f"'{PRIVACY}'", 2),  # link and its tooltip
])

# 6. Installer (MSI) publisher and licence text.
edit("res/msi/preprocess.py", [
    ('default="Purslane Tech Pte. Ltd.",', f'default="{PUBLISHER}",'),
])

# 7. Icons and logos.
icons = HERE / "icons"
copies = {
    "icon.png": ["res/icon.png"],
    "icon.ico": ["res/icon.ico", "flutter/windows/runner/resources/app_icon.ico",
                 "flutter/assets/icon.ico"],
    "tray-icon.ico": ["res/tray-icon.ico"],
    "32x32.png": ["res/32x32.png"],
    "64x64.png": ["res/64x64.png"],
    "128x128.png": ["res/128x128.png"],
    "128x128@2x.png": ["res/128x128@2x.png"],
    "icon.svg": ["flutter/assets/icon.svg"],
    "icon-48.png": ["flutter/assets/icon.png"],
    "logo.png": ["flutter/assets/logo.png"],
    "logo_light.png": ["flutter/assets/logo_light.png"],
    "logo_dark.png": ["flutter/assets/logo_dark.png"],
}
for src, dsts in copies.items():
    for dst in dsts:
        shutil.copyfile(icons / src, ROOT / dst)
        changed.append(dst)

print(f"Branded as {NAME}: {len(set(changed))} files changed")
