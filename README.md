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

## For the maintainer

- App name, website, server address and key: [.github/fardesk/brand.json](.github/fardesk/brand.json)
- Icons and logo: [.github/fardesk/icons](.github/fardesk/icons), drawn by `make_icons.py`
- Builds: the **Build FarDesk for Windows** workflow in the Actions tab. It runs by itself whenever `.github/fardesk/` changes and publishes to Releases.
- RustDesk version: this repository holds the source of **RustDesk 1.5.5** (commit `c8fcee5`). RustDesk's own automatic workflows were removed so they don't publish RustDesk-branded builds here; `bridge.yml`, `flutter-build.yml` and the always-on-top helper workflow are kept because the FarDesk build reuses them. To move to a newer RustDesk, replace the source with the new release, keeping the FarDesk files above, and run the build: the branding is applied at build time, and the build stops with a clear message if a line it changes has moved.

## Credits and licence

FarDesk is built on [RustDesk](https://github.com/rustdesk/rustdesk) by Purslane Tech Pte. Ltd. and its contributors, and is licensed under the **GNU AGPL-3.0**, like RustDesk ([LICENCE](LICENCE)). The full source code of every release is in this repository.

**Changes from RustDesk 1.5.5** (December 2026): the app name, icons, logos, links, publisher details and server settings, made at build time by [`.github/fardesk/apply_branding.py`](.github/fardesk/apply_branding.py); plus the FarDesk build workflow, server kit and documents.

FarDesk is an independent project. It is not made, endorsed or supported by the RustDesk team. "RustDesk" is their trademark. For RustDesk's own documentation, see the [RustDesk README](https://github.com/rustdesk/rustdesk#readme).
