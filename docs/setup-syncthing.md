# Syncthing Setup

Syncthing is the recommended regular update path because it works across local networks and remote networks once both devices are connected.

## Phone

1. Install Syncthing or Syncthing-Fork.
2. Create or choose a folder that will receive Musicolet backup files.
3. Share that folder with the computer.
4. Keep the folder limited to backups and exports needed by this workflow.

## Windows

1. Install Syncthing for Windows.
2. Add the phone device ID.
3. Accept the shared folder from the phone.
4. Map it to a local path, such as `data\incoming`.
5. Run extraction against the newest backup in that folder.

```powershell
musicolet-mcp update-latest data\incoming --out-dir outputs\latest
```

## Tailscale vs Syncthing

Tailscale creates private network reachability. Syncthing synchronizes files. For this workflow, Syncthing is the better primary tool because the output needed by the extractor is a file. Tailscale can still help if you later want remote ADB, a small phone-side service, or access to a home machine while away from the local network.
