#!/usr/bin/env bash
# Installation auf dem Ubuntu-Kiosk-Rechner im Vereinsheim.
# Nutzung: sudo ./deploy/install.sh
set -euo pipefail

INSTALL_DIR="${TENNIS_VIS_INSTALL_DIR:-/opt/tennis-vis}"
APP_USER="${TENNIS_VIS_USER:-tennis-vis}"
KIOSK_USER="${TENNIS_VIS_KIOSK_USER:-kiosk}"
SOURCE_DIR="$(cd "$(dirname "$0")/.." && pwd)"

if [[ "${EUID}" -ne 0 ]]; then
  echo "Bitte mit sudo ausführen: sudo $0" >&2
  exit 1
fi

echo "==> Pakete installieren …"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq \
  python3 python3-venv python3-pip \
  chromium-browser curl rsync \
  || apt-get install -y -qq python3 python3-venv python3-pip chromium curl rsync

echo "==> Benutzer anlegen …"
if ! id "${APP_USER}" &>/dev/null; then
  useradd --system --home "${INSTALL_DIR}" --shell /usr/sbin/nologin "${APP_USER}"
fi

if ! id "${KIOSK_USER}" &>/dev/null; then
  useradd --create-home --shell /bin/bash "${KIOSK_USER}"
fi

echo "==> Anwendung nach ${INSTALL_DIR} …"
mkdir -p "${INSTALL_DIR}"
rsync -a --delete \
  --exclude '.venv' \
  --exclude '.git' \
  --exclude '__pycache__' \
  --exclude 'data/' \
  "${SOURCE_DIR}/" "${INSTALL_DIR}/"

mkdir -p "${INSTALL_DIR}/data"
chown -R "${APP_USER}:${APP_USER}" "${INSTALL_DIR}"

echo "==> Python-Umgebung …"
sudo -u "${APP_USER}" python3 -m venv "${INSTALL_DIR}/.venv"
sudo -u "${APP_USER}" "${INSTALL_DIR}/.venv/bin/pip" install -q -r "${INSTALL_DIR}/requirements.txt"

echo "==> Konfiguration …"
mkdir -p /etc/tennis-vis
if [[ ! -f /etc/tennis-vis/config.env ]]; then
  cp "${INSTALL_DIR}/deploy/config.env.example" /etc/tennis-vis/config.env
  sed -i "s/^TENNIS_VIS_USER=.*/TENNIS_VIS_USER=${APP_USER}/" /etc/tennis-vis/config.env
  sed -i "s/^TENNIS_VIS_KIOSK_USER=.*/TENNIS_VIS_KIOSK_USER=${KIOSK_USER}/" /etc/tennis-vis/config.env
fi

chmod +x "${INSTALL_DIR}/deploy/scripts/"*.sh "${INSTALL_DIR}/deploy/install.sh"
chmod +x "${INSTALL_DIR}/deploy/hardening/"*.sh
chmod +x "${INSTALL_DIR}/deploy/tailscale/"*.sh

echo "==> systemd-Dienst …"
cp "${INSTALL_DIR}/deploy/systemd/tennis-vis.service" /etc/systemd/system/tennis-vis.service
systemctl daemon-reload
systemctl enable tennis-vis.service
systemctl restart tennis-vis.service

echo "==> Kiosk-Autostart für ${KIOSK_USER} …"
KIOSK_HOME="$(getent passwd "${KIOSK_USER}" | cut -d: -f6)"
AUTOSTART_DIR="${KIOSK_HOME}/.config/autostart"
mkdir -p "${AUTOSTART_DIR}"
cp "${INSTALL_DIR}/deploy/autostart/tennis-vis-kiosk.desktop" "${AUTOSTART_DIR}/"
chown -R "${KIOSK_USER}:${KIOSK_USER}" "${KIOSK_HOME}/.config"

echo ""
echo "Installation abgeschlossen."
echo "  Dienst:  systemctl status tennis-vis"
echo "  URL:     http://127.0.0.1:8000"
echo ""
echo "Nächste Schritte:"
echo "  1. sudo ${INSTALL_DIR}/deploy/scripts/configure-autologin.sh ${KIOSK_USER}"
echo "  2. sudo ${INSTALL_DIR}/deploy/tailscale/setup-tailscale.sh"
echo "  3. sudo ${INSTALL_DIR}/deploy/hardening/apply-hardening.sh"
echo "  4. Rechner neu starten und Kiosk testen"
