# Phase 5 – Kiosk-Betrieb im Vereinsheim

Diese Dateien richten den **Ubuntu-Rechner** im Verein ein:

1. **FastAPI** als systemd-Dienst (läuft nach Neustart automatisch)
2. **Chromium** im Kiosk-Modus (Vollbild, Autostart nach Anmeldung)
3. **Grund-Absicherung** (Firewall, Updates, SSH)
4. **Tailscale** für sicheren Fernzugriff (SSH, Wartung)

Entwicklung unter Windows/WSL bleibt unverändert; `install.sh` ist nur für den Produktionsrechner gedacht.

---

## Voraussetzungen

- Ubuntu 22.04 oder 24.04 (Desktop empfohlen für Kiosk)
- Netzwerk im Verein
- Tailscale-Account (kostenlos für kleine Teams)
- SSH-Schlüssel für den Admin-Benutzer (empfohlen)

---

## Installation (einmalig)

Projekt auf den Rechner kopieren (z. B. per `git clone`), dann:

```bash
cd tennis_vis
sudo ./deploy/install.sh
```

Optional andere Pfade/Benutzer:

```bash
sudo TENNIS_VIS_INSTALL_DIR=/opt/tennis-vis TENNIS_VIS_KIOSK_USER=kiosk ./deploy/install.sh
```

### Autologin (Kiosk-Benutzer)

```bash
sudo ./deploy/scripts/configure-autologin.sh kiosk
```

Danach **neu starten**. Der Benutzer `kiosk` sollte sich automatisch anmelden; Chromium startet nach ein paar Sekunden mit der Platzbuchung.

---

## Tailscale

```bash
sudo ./deploy/tailscale/setup-tailscale.sh
```

Auth-Key unter [Tailscale Admin → Keys](https://login.tailscale.com/admin/settings/keys) erzeugen.

Vom eigenen PC (mit installiertem Tailscale):

```bash
ssh ihr-admin@<tailscale-ip>
sudo systemctl status tennis-vis
```

Die App lauscht nur auf **127.0.0.1:8000** – Mitglieder nutzen den Bildschirm am Verein, nicht die Tailscale-IP im Browser.

---

## Absicherung

```bash
sudo ./deploy/hardening/apply-hardening.sh
```

- UFW: eingehend standardmäßig blockiert, SSH erlaubt
- Automatische Sicherheitsupdates
- SSH: kein Root-Login

**Nach** funktionierendem Tailscale-SSH optional SSH nur über Tailscale:

```bash
sudo SSH_VIA_TAILSCALE_ONLY=1 ./deploy/hardening/apply-hardening.sh
```

Passwort-SSH deaktivieren (nur mit eingerichtetem Schlüssel):

```bash
sudo DISABLE_SSH_PASSWORD=1 ./deploy/hardening/apply-hardening.sh
```

---

## Betrieb

| Aktion | Befehl |
|--------|--------|
| Dienst-Status | `systemctl status tennis-vis` |
| Neu starten | `sudo systemctl restart tennis-vis` |
| Logs | `journalctl -u tennis-vis -f` |
| Update deployen | `cd /opt/tennis-vis && sudo git pull && sudo ./deploy/install.sh` |

Datenbank: `/opt/tennis-vis/data/tennis.db` (Backup regelmäßig kopieren).

---

## Kiosk-Verhalten

- Startskript: `deploy/scripts/start-kiosk.sh`
- Wartet bis die API antwortet, dann Chromium mit `--kiosk --app=http://127.0.0.1:8000`
- Autostart: `~kiosk/.config/autostart/tennis-vis-kiosk.desktop`

Tipps am Gerät:

- Bildschirmschoner und Energiesparen deaktivieren
- Updates außerhalb der Vereinszeiten einspielen
- Kiosk-Benutzer **keine** sudo-Rechte geben

---

## Checkliste Phase 5

- [ ] `install.sh` ausgeführt, `systemctl status tennis-vis` aktiv
- [ ] Autologin + Kiosk-Browser nach Reboot
- [ ] Tailscale verbunden, SSH vom Admin-PC möglich
- [ ] `apply-hardening.sh` ausgeführt
- [ ] Testbuchung am Vereinsrechner
