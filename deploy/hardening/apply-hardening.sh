#!/usr/bin/env bash
# Grundlegende Absicherung für den Vereins-Kiosk-Rechner (Ubuntu).
# Vorher Tailscale einrichten, wenn SSH nur über Tailscale erlaubt werden soll.
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Bitte mit sudo ausführen." >&2
  exit 1
fi

SSH_VIA_TAILSCALE_ONLY="${SSH_VIA_TAILSCALE_ONLY:-0}"

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq ufw unattended-upgrades apt-listchanges

# Automatische Sicherheitsupdates
cat >/etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
APT::Periodic::AutocleanInterval "7";
EOF

# SSH absichern (nur wenn sshd_config existiert)
if [[ -f /etc/ssh/sshd_config ]]; then
  sed -i 's/^#\?PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config
  sed -i 's/^#\?PubkeyAuthentication.*/PubkeyAuthentication yes/' /etc/ssh/sshd_config
  if [[ "${DISABLE_SSH_PASSWORD:-0}" == "1" ]]; then
    sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
  fi
  systemctl reload ssh || systemctl reload sshd || true
fi

# Firewall
ufw --force reset
ufw default deny incoming
ufw default allow outgoing

if [[ "${SSH_VIA_TAILSCALE_ONLY}" == "1" ]]; then
  echo "SSH nur über Tailscale-Interface (tailscale0) …"
  ufw allow in on tailscale0 to any port 22 proto tcp comment 'SSH via Tailscale'
else
  ufw allow OpenSSH comment 'SSH (vor Tailscale-Only-Umstellung)'
fi

# Lokale Web-App nur auf localhost – kein eingehender Port 8000 nötig
ufw --force enable

# Unnötige Dienste deaktivieren (falls vorhanden, Fehler ignorieren)
for svc in cups bluetooth avahi-daemon; do
  systemctl disable --now "${svc}" 2>/dev/null || true
done

echo ""
echo "Hardening abgeschlossen."
echo "  - UFW aktiv (Standard: eingehend blockiert)"
echo "  - Unattended-Upgrades für Sicherheitspatches"
echo "  - SSH: Root-Login aus, Schlüssel-Login bevorzugt"
if [[ "${SSH_VIA_TAILSCALE_ONLY}" != "1" ]]; then
  echo ""
  echo "Nach Tailscale-Einrichtung optional:"
  echo "  sudo SSH_VIA_TAILSCALE_ONLY=1 $(readlink -f "$0")"
fi
