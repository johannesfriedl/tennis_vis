#!/usr/bin/env bash
# Automatische Anmeldung für den Kiosk-Benutzer (GDM3 / Ubuntu Desktop).
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Bitte mit sudo ausführen." >&2
  exit 1
fi

KIOSK_USER="${1:-${TENNIS_VIS_KIOSK_USER:-kiosk}}"

if ! id "${KIOSK_USER}" &>/dev/null; then
  echo "Benutzer existiert nicht: ${KIOSK_USER}" >&2
  exit 1
fi

if [[ -f /etc/gdm3/custom.conf ]]; then
  sed -i 's/^#\?AutomaticLoginEnable=.*/AutomaticLoginEnable=true/' /etc/gdm3/custom.conf
  if grep -q '^AutomaticLogin=' /etc/gdm3/custom.conf; then
    sed -i "s/^#\?AutomaticLogin=.*/AutomaticLogin=${KIOSK_USER}/" /etc/gdm3/custom.conf
  else
    printf '\n[daemon]\nAutomaticLogin=%s\n' "${KIOSK_USER}" >> /etc/gdm3/custom.conf
  fi
  echo "GDM3: Autologin für ${KIOSK_USER} gesetzt (/etc/gdm3/custom.conf)."
elif command -v lightdm &>/dev/null; then
  cat >"/etc/lightdm/lightdm.conf.d/50-tennis-vis-kiosk.conf" <<EOF
[Seat:*]
autologin-user=${KIOSK_USER}
autologin-user-timeout=0
EOF
  echo "LightDM: Autologin für ${KIOSK_USER} gesetzt."
else
  echo "Weder GDM3 noch LightDM gefunden. Autologin bitte manuell konfigurieren." >&2
  exit 1
fi

echo "Nach Reboot startet ${KIOSK_USER} automatisch; der Browser öffnet die Platzbuchung."
