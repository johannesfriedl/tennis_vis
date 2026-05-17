#!/usr/bin/env bash
# Tailscale auf dem Vereinsrechner einrichten (einmalig).
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Bitte mit sudo ausführen." >&2
  exit 1
fi

if ! command -v tailscale >/dev/null 2>&1; then
  echo "Installiere Tailscale …"
  curl -fsSL https://tailscale.com/install.sh | sh
fi

echo ""
echo "Tailscale anmelden (Auth-Key aus https://login.tailscale.com/admin/settings/keys ):"
echo ""
read -r -p "Auth-Key (tskey-auth-…, leer = interaktiv): " AUTH_KEY

if [[ -n "${AUTH_KEY}" ]]; then
  tailscale up --auth-key="${AUTH_KEY}" --ssh
else
  tailscale up --ssh
fi

echo ""
echo "Tailscale-Status:"
tailscale status
echo ""
IP="$(tailscale ip -4 2>/dev/null || true)"
if [[ -n "${IP}" ]]; then
  echo "Vom Admin-PC aus (mit Tailscale):"
  echo "  ssh <benutzer>@${IP}"
  echo "  Browser: http://${IP}:8000  (nur wenn Port freigegeben – Standard: nur localhost)"
  echo ""
  echo "Die Platzbuchung läuft standardmäßig nur auf 127.0.0.1:8000 (Kiosk lokal)."
  echo "Für Remote-Wartung reicht SSH; Updates per git pull + systemctl restart tennis-vis."
fi
