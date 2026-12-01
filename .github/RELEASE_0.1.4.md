## VALORANT Rank Yoinker 0.1.4

This maintenance release fixes the window staying on **DISCONNECTED** on some PCs.

### Changes

- Fixes the tracker window showing **DISCONNECTED** when port 1100 is in use by
  another program or reserved by Windows (for example by Hyper-V, WSL or Docker).
  vRY now uses the next free port automatically, and the window finds it on its own.
- Fixes a crash during matches when vRY could not open its local port.
- Replaces the misleading "blocked by the firewall" message with an accurate
  port error.
- The **vRY Mobile** line now shows the port actually in use. If port 1100 was
  unavailable, this port can change between launches.

### Upgrading

Installs from 0.1.3 update automatically. If you are on 0.1.1 or 0.1.2 and used
the installer, download and run `vry-0.1.4-setup.exe` once.

### Downloads

- `vry-0.1.4-setup.exe` — recommended Windows installer.
- `vry-0.1.4-portable.zip` — portable onedir build.

### Notes

- VALORANT must be running for tracker data to be collected.
- If data is missing or incorrect, close and reopen the application.
- The **REFRESH** button checks the current menu/state and does not force a
  complete new Riot data collection.
