# RustDesk's own build workflows (inactive copies)

These are RustDesk's GitHub Actions workflows, exactly as RustDesk released them with the RustDesk version in this repository. GitHub runs only files in `.github/workflows/`, so nothing here runs.

FarDesk's build (`.github/workflows/fardesk.yml`) reads them so that it stays in step with RustDesk:

- `flutter-build.yml`: Flutter, Rust, LLVM and vcpkg versions, and the SHA-256 of every file the Windows build downloads;
- `bridge.yml`: the tool versions and the exact commands that generate the Flutter–Rust bridge;
- `third-party-RustDeskTempTopMostWindow.yml`: the pinned commit of the always-on-top helper.

They live here, not in `.github/workflows/`, because GitHub does not let an automatic job change files in `.github/workflows/`. With them here, the weekly **Update to the latest RustDesk** job can move FarDesk to a new RustDesk release on its own.
