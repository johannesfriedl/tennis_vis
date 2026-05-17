#!/usr/bin/env bash
# Startet Chromium im Kiosk-Modus (nach Autologin / Desktop-Session).
set -euo pipefail

INSTALL_DIR="${TENNIS_VIS_INSTALL_DIR:-/opt/tennis-vis}"
# shellcheck source=/dev/null
if [[ -f /etc/tennis-vis/config.env ]]; then
  set -a
  # shellcheck disable=SC1091
  source /etc/tennis-vis/config.env
  set +a
fi

export TENNIS_VIS_URL="${TENNIS_VIS_URL:-http://127.0.0.1:8000}"

"${INSTALL_DIR}/deploy/scripts/wait-for-backend.sh"

CHROMIUM=""
for candidate in chromium-browser chromium google-chrome-stable google-chrome; do
  if command -v "${candidate}" >/dev/null 2>&1; then
    CHROMIUM="${candidate}"
    break
  fi
done

if [[ -z "${CHROMIUM}" ]]; then
  echo "Chromium/Chrome nicht gefunden. Bitte installieren: sudo apt install chromium-browser" >&2
  exit 1
fi

# Bereits laufenden Kiosk nicht doppelt starten
if pgrep -f "${CHROMIUM}.*--kiosk.*${TENNIS_VIS_URL}" >/dev/null 2>&1; then
  exit 0
fi

exec "${CHROMIUM}" \
  --kiosk \
  --app="${TENNIS_VIS_URL}" \
  --noerrdialogs \
  --disable-infobars \
  --disable-session-crashed-bubble \
  --disable-restore-session-state \
  --no-first-run \
  --disable-translate \
  --check-for-update-interval=31536000 \
  --overscroll-history-navigation=0 \
  --disable-features=TranslateUI
