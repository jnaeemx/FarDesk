# Setting up the FarDesk server

FarDesk needs one small always-on Linux server, like UltraViewer's own servers:

- the **ID server** gives every PC its ID and introduces two PCs to each other;
- the **relay** carries the session when the two PCs can't connect directly.

It is RustDesk Server OSS, which is free and open source. Sessions stay end-to-end encrypted, so the server cannot see the screens.

## 1. Get a server

Any Linux VPS with a public IP address works. The smallest plan is plenty for personal and small-business use.

- **Paid VPS (easiest):** Hetzner, DigitalOcean, Vultr, Linode and similar. Pick **Ubuntu 24.04** and the cheapest plan, in a region near your users (Singapore or Mumbai for Bangladesh).
- **Oracle Cloud Always Free:** free, but signing up asks for a card to verify you. Create an **Ubuntu** instance.

Note the server's **public IP address** and how to log in (an SSH key or a password).

## 2. Open the ports in the provider's firewall

In the provider's control panel, allow incoming:

| Protocol | Ports |
|---|---|
| TCP | 21115, 21116, 21117, 21118, 21119 |
| UDP | 21116 |

- Oracle: *Networking › Virtual cloud networks › your VCN › Security Lists › Add Ingress Rules* (source `0.0.0.0/0`).
- Hetzner: *Firewalls* (only if you attached one). DigitalOcean and Vultr: only if you created a cloud firewall.

## 3. Install

On Windows, open **Terminal** or **PowerShell** and log in to the server:

```
ssh root@YOUR.SERVER.IP          (Oracle: ssh ubuntu@YOUR.SERVER.IP)
```

Then paste this one line:

```
curl -fsSL https://raw.githubusercontent.com/jnaeemx/FarDesk/main/.github/fardesk/server/install.sh | sudo bash
```

It installs Docker, opens the ports on the server itself, starts the ID server and relay, and keeps them running after reboots. At the end it prints two lines like:

```
"id_server": "203.0.113.10",
"public_key": "AbCd...xyz=",
```

## 4. Put the server into the app

Send both lines to Claude, or do it yourself on GitHub:

1. Open `.github/fardesk/brand.json` in the FarDesk repository and click the pencil icon.
2. Paste the two values between the empty quotes of `id_server` and `public_key`.
3. Click **Commit changes**.

A new build starts by itself (Actions tab). About 40 minutes later, the new version is on the **Releases** page, and installed copies of FarDesk update to it by themselves within a day (once the `FARDESK_UPDATE_KEY` secret is set; see "Updates" in the main README). Until a copy has updated, it still uses the test servers.

## Keeping it running

- The server's private key is in `/opt/fardesk-server/data`. **Back it up.** If it is lost, every FarDesk app must be rebuilt with the new key.
- Update the server: `cd /opt/fardesk-server && sudo docker compose pull && sudo docker compose up -d`
- See what it is doing: `cd /opt/fardesk-server && sudo docker compose logs --tail 50`
- With `-k _` (already set), only apps built with your key can use your server and relay, so strangers can't use your bandwidth.
