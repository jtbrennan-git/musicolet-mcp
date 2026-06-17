# USB Setup

Use USB when you want explicit manual control over each transfer.

1. Export a Musicolet backup on the phone.
2. Connect the phone by USB.
3. Set Android USB mode to file transfer.
4. Copy the backup ZIP to a local folder, such as `data\incoming`.
5. Run extraction:

```powershell
musicolet-mcp extract data\incoming\backup.zip --out-dir outputs\latest
```

If an agent is controlling the device with ADB, prefer pulling only the backup file or a dedicated sync folder. Avoid broad recursive pulls from shared storage.
