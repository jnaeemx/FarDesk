# FarDesk privacy statement

FarDesk is a remote desktop app published by Sk Md Jannatul Naeem. It is based on the open-source [RustDesk](https://github.com/rustdesk/rustdesk) client.

## What leaves your PC

- **To the FarDesk server:** while FarDesk is running, it registers with the FarDesk ID server so that others can reach it by its ID. The server keeps the ID, the app's public key, a device identifier and the IP address it was last seen from. It needs these to connect two PCs.
- **During a session:** the screen, keyboard, mouse, clipboard, chat and transferred files go between the two PCs, directly when possible or through the FarDesk relay when not. They are end-to-end encrypted, so the server and relay cannot read them. Nothing from a session is stored on the server.
- FarDesk has no advertising, no analytics and no tracking.

## Test builds

Builds marked "pre-release" on the Releases page have no FarDesk server set yet. They use RustDesk's public test servers, where [RustDesk's own privacy policy](https://rustdesk.com/privacy.html) applies.

## Your control

- Nobody can connect unless you accept them on your screen, or they have your ID **and** your password (the one-time password FarDesk shows, or a permanent one you set yourself). You can end any session at once from the window that shows who is connected.
- Quitting FarDesk (or uninstalling it) stops it from registering with the server.

## Contact

Questions: <https://github.com/jnaeemx/FarDesk>.
