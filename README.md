<p align="center">
  <img src=".github/fardesk/icons/128x128@2x.png" width="128" alt="FarDesk icon">
</p>

<h1 align="center">FarDesk</h1>

<p align="center"><b>Free remote desktop for Windows: see and control a faraway PC with an ID and a password.</b></p>

<p align="center"><a href="https://github.com/jnaeemx/FarDesk/releases/latest"><b>⬇ Download for Windows</b></a></p>

---

FarDesk puts a faraway desk in front of you: help family and customers, or reach your own PC from anywhere, the way UltraViewer, AnyDesk and TeamViewer do.

## Features

- **Connect with an ID and password.** No accounts and no router setup.
- **Full control:** screen, mouse and keyboard, several monitors.
- **File transfer** in both directions.
- **Chat** during a session.
- **Clipboard sync:** copy on one PC, paste on the other.
- **Unattended access:** install it, set a permanent password, and connect even when nobody is at the other PC.
- **Updates itself** from this page's Releases, only with updates signed by FarDesk's own key, and never during a session.
- **End-to-end encrypted** sessions. No ads and no tracking. See the [privacy statement](docs/fardesk/PRIVACY.md).

## How to use it

1. Install FarDesk on both PCs: run `FarDesk-…-x64.exe` (it can run without installing, or install itself) or the `.msi` installer.
2. The PC to be helped reads out its **ID** and **one-time password**.
3. The helper types the ID into *Control Remote Desktop*, clicks **Connect** and enters the password.

> ⚠️ **Never** let a stranger who phones or messages you connect to your PC. Real banks, Microsoft and mobile operators will not ask you to install a remote desktop app.

## Windows warnings

The downloads are not code-signed yet, so Windows SmartScreen may say *"Windows protected your PC"* (click **More info › Run anyway**). Antivirus programs often flag every new remote-access tool. Each release lists SHA-256 checksums so you can check that your file is the one built here.

## Running your own server

FarDesk connects through its own small server. To set one up, see [.github/fardesk/server/README.md](.github/fardesk/server/README.md).

## Updates

Installed copies of FarDesk check this repository once a day. When a newer release is published, they download it, check it, and install it the next time no remote session is running. People can turn this off in *Settings › General › Auto update*, or update by hand with the **Update** button that appears on the home screen.

An update is installed only if its file list (`fardesk-update.json`) carries a valid signature from FarDesk's update key. The public half of that key is built into the app; the private half is the repository secret **`FARDESK_UPDATE_KEY`** (Settings › Secrets and variables › Actions). Releases built without that secret still publish the installers, but installed copies won't update to them. After every release, the build checks the published files exactly the way an installed copy does.

Keep a backup of the key file. If the key is lost, installed copies can't verify new updates, and everyone has to download the next version by hand once.

## Staying current with RustDesk

Every Monday, the **Update to the latest RustDesk** workflow checks for a new stable RustDesk release. If there is one, it moves the source to it, keeping all FarDesk files, checks that FarDesk's changes still apply, pushes, and builds a new FarDesk release, which installed copies then pick up. If FarDesk's changes no longer fit, it pushes nothing and opens an issue here. You can also run it by hand from the Actions tab, optionally naming a RustDesk version.

## For the maintainer

- App name, website, server address and key, update key: [.github/fardesk/brand.json](.github/fardesk/brand.json)
- Icons and logo: [.github/fardesk/icons](.github/fardesk/icons), drawn by `make_icons.py`
- Builds: the **Build FarDesk for Windows** workflow in the Actions tab. It runs by itself whenever `.github/fardesk/` changes and publishes to Releases. Versions look like `1.5.5-12`: RustDesk's version, then FarDesk's build number.
- RustDesk version: this repository holds the source of **RustDesk 1.5.5** (commit `c8fcee5`). RustDesk's own workflows are kept as inactive reference copies in [.github/fardesk/upstream-workflows](.github/fardesk/upstream-workflows); the FarDesk build reads its versions, download checksums and bridge commands from them.
- FarDesk's changes to RustDesk are made at build time by `apply_branding.py` (name, icons, links, server) and `apply_updates.py` (self-update), so the RustDesk files in this repository stay exactly as released. If RustDesk moves a line they change, the build stops and names the file.

## Credits and licence

FarDesk is built on [RustDesk](https://github.com/rustdesk/rustdesk) by Purslane Tech Pte. Ltd. and its contributors, and is licensed under the **GNU AGPL-3.0**, like RustDesk ([LICENCE](LICENCE)). The full source code of every release is in this repository.

**Changes from RustDesk 1.5.5** (December 2026): the app name, icons, logos, links, publisher details and server settings, made at build time by [`.github/fardesk/apply_branding.py`](.github/fardesk/apply_branding.py); self-updating from this repository's releases, made by [`.github/fardesk/apply_updates.py`](.github/fardesk/apply_updates.py); plus the FarDesk build and update workflows, server kit and documents.

FarDesk is an independent project. It is not made, endorsed or supported by the RustDesk team. "RustDesk" is their trademark. For RustDesk's own documentation, see the [RustDesk README](https://github.com/rustdesk/rustdesk#readme).
