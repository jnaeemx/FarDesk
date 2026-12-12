#!/usr/bin/env bash
# Installs the FarDesk server (RustDesk Server OSS: hbbs + hbbr) on an Ubuntu or
# Debian VPS and prints the two values the FarDesk app needs.
#
#   curl -fsSL https://raw.githubusercontent.com/jnaeemx/FarDesk/main/.github/fardesk/server/install.sh | sudo bash
#
# To use a domain name instead of the server's IP address, add it at the end:
#   ... | sudo bash -s -- remote.example.com
set -euo pipefail

DIR=/opt/fardesk-server
RAW=https://raw.githubusercontent.com/jnaeemx/FarDesk/main/.github/fardesk/server
TCP_PORTS="21115 21116 21117 21118 21119"
UDP_PORTS="21116"

say() { printf '\n\033[1;36m== %s\033[0m\n' "$*"; }
die() { printf '\n\033[1;31mError: %s\033[0m\n' "$*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || die "run this with sudo"
# When run from a downloaded copy of the repository, use the compose.yml beside it.
LOCAL_COMPOSE=""
if [ -f "$0" ] && [ -f "$(dirname "$0")/compose.yml" ]; then
  LOCAL_COMPOSE="$(cd "$(dirname "$0")" && pwd)/compose.yml"
fi
command -v curl >/dev/null || { apt-get update -qq && apt-get install -y -qq curl; }

say "1/4 Docker"
if ! command -v docker >/dev/null; then
  curl -fsSL https://get.docker.com | sh
fi
systemctl enable --now docker >/dev/null 2>&1 || true
docker compose version >/dev/null || die "docker compose is missing; install the docker-compose-plugin package"

say "2/4 Address"
ADDR="${1:-}"
if [ -z "$ADDR" ]; then
  ADDR="$(curl -fsS4 --max-time 10 https://api.ipify.org || curl -fsS4 --max-time 10 https://ifconfig.me || true)"
fi
[[ "$ADDR" =~ ^[A-Za-z0-9.-]+$ ]] || die "could not work out this server's public address; run again with it at the end: ... | sudo bash -s -- 203.0.113.10"
echo "Clients will reach this server at: $ADDR"

mkdir -p "$DIR"
cd "$DIR"
if [ -n "$LOCAL_COMPOSE" ]; then
  cp "$LOCAL_COMPOSE" compose.yml
else
  curl -fsSL "$RAW/compose.yml" -o compose.yml
fi
printf 'PUBLIC_ADDRESS=%s\n' "$ADDR" > .env

say "3/4 Firewall on this machine"
if command -v ufw >/dev/null && ufw status | grep -q "Status: active"; then
  for p in $TCP_PORTS; do ufw allow "$p/tcp" >/dev/null; done
  for p in $UDP_PORTS; do ufw allow "$p/udp" >/dev/null; done
  echo "ufw: ports opened"
elif command -v iptables >/dev/null && iptables -S INPUT 2>/dev/null | grep -q -- "-j REJECT"; then
  # Oracle Cloud's Ubuntu images reject everything but SSH with iptables rules,
  # so the ports are allowed just above the first REJECT rule.
  at="$(iptables -L INPUT --line-numbers -n | awk '$2=="REJECT"{print $1; exit}')"
  for p in $TCP_PORTS; do iptables -C INPUT -p tcp --dport "$p" -j ACCEPT 2>/dev/null || iptables -I INPUT "$at" -p tcp --dport "$p" -j ACCEPT; done
  for p in $UDP_PORTS; do iptables -C INPUT -p udp --dport "$p" -j ACCEPT 2>/dev/null || iptables -I INPUT "$at" -p udp --dport "$p" -j ACCEPT; done
  if command -v netfilter-persistent >/dev/null; then netfilter-persistent save >/dev/null 2>&1 || true; fi
  echo "iptables: ports opened"
else
  echo "No local firewall found that blocks the ports."
fi

say "4/4 Starting the server"
docker compose pull -q
docker compose up -d
for _ in $(seq 1 60); do
  [ -s data/id_ed25519.pub ] && break
  sleep 1
done
[ -s data/id_ed25519.pub ] || die "the server did not create its key; see: docker compose -f $DIR/compose.yml logs"
KEY="$(tr -d '\r\n' < data/id_ed25519.pub)"

cat <<EOF

============================================================
 FarDesk server is running.

 Put these two lines in brand.json (or send them to Claude):

   "id_server": "$ADDR",
   "public_key": "$KEY",

 Keep the folder $DIR/data safe: it holds the server's private
 key. If it is lost, every FarDesk app has to be rebuilt.

 Also open these ports in your cloud provider's firewall
 (Oracle "Security List", Hetzner "Firewall", etc.):
   TCP 21115-21119   and   UDP 21116
============================================================
EOF
