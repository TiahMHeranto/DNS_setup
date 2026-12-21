#!/bin/bash
set -euo pipefail

repo_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
sudo install -d -o root -g root -m 755 /usr/local/lib/dns-setup
sudo install -d -o root -g root -m 755 /var/lib/dns-setup
sudo install -o root -g root -m 644 "$repo_dir/backend/app/host_config.py" \
  /usr/local/lib/dns-setup/host_config.py
sudo install -o root -g root -m 755 "$repo_dir/scripts/dns-setup-apply" \
  /usr/local/sbin/dns-setup-apply
printf '%s\n' 'Host helper installed. Start or restart it with bash scripts/start-companion.sh.'
