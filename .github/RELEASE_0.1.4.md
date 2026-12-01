## VALORANT Rank Yoinker 0.1.4

This maintenance release fixes the window staying on **DISCONNECTED** on some PCs
and fixes automatic updates not installing.

### Changes

- Fixes the tracker window showing **DISCONNECTED** when port 1100 is in use by
  another program or reserved by Windows (for example by Hyper-V, WSL or Docker).
  vRY now uses the next free port automatically, and the window finds it on its own.
- Fixes a crash during matches when vRY could not open its local port.
- Replaces the misleading "blocked by the firewall" message with an accurate
  port error.
- The **vRY Mobile** line now shows the port actually in use. If port 1100 was
  unavailable, this port can change between launches.
- Fixes automatic updates downloading but never installing for installs under
  `C:\Program Files (x86)`, and for Windows usernames that contain a space.

### Upgrading

The updater in earlier versions downloads updates but cannot install them.
If you used the installer, download and run `vry-0.1.4-setup.exe` once.
Future updates will then install automatically.

### Downloads

- `vry-0.1.4-setup.exe` — recommended Windows installer.
- `vry-0.1.4-portable.zip` — portable onedir build.

### Notes

- VALORANT must be running for tracker data to be collected.
- If data is missing or incorrect, close and reopen the application.
- The **REFRESH** button checks the current menu/state and does not force a
  complete new Riot data collection.
