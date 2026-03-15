# Raspberry Pi Continuous Video Recorder

A simple system for continuous video recording with a Raspberry Pi camera module. Old files are automatically deleted. All settings are managed via a JSON file. Future plans include Web-GUI control.

## Requirements

- Raspberry Pi OS with `rpicam-vid` available
- Python 3.11 or later (for running `recorder.py`)
- Camera enabled and `libcamera` commands working

## Configuration

Configure recording and storage options in `config.json`.

| Key                 | Description                                                          |
| ------------------- | -------------------------------------------------------------------- |
| `storage_path`      | Directory to store recorded files (created automatically)            |
| `segment_minutes`   | Recording duration per file in minutes. 0 = unlimited                |
| `retention_generations` | Number of latest files to keep                                   |
| `width` / `height`  | Recording resolution (e.g. 1920x1080 or 4056x3040)                   |
| `framerate`         | Framerate (e.g. 30)                                                  |
| `bitrate`           | Output bitrate (if omitted, encoder decides)                         |
| `codec` / `profile` | Codec/profile for `rpicam-vid` (e.g. `h264` / `video`)               |
| `extra_args`        | Additional CLI arguments. Nested arrays are flattened                |
| `log_level`         | Log level (`DEBUG`/`INFO`/`WARNING`/`ERROR`)                         |

Output format is fixed to MPEG-TS (`.ts`) in this project.
Recorded files are named with the `autorecord_` prefix, and retention cleanup only targets files with that prefix.

Only required keys need to be specified. Flexible for extension.

## Usage

```bash
python3 recorder.py
```

Place `config.json` in the same directory as `recorder.py`. Restart after changing settings.

## Quick 5-second check

Use this command for a short smoke test:

```bash
timeout 5 python3 recorder.py
```

Expected behavior:
- Recorder starts and opens one segment.
- After 5 seconds, `timeout` stops the process.
- The in-progress TS file is kept in `output/`.
- The file is usually playable, though the final frame can be corrupted when interrupted.
- Exit code is `124` (normal for `timeout`).

## Example: systemd Service

Copy `systemd/recorder.service` to `/etc/systemd/system/` and edit `ExecStart` to match your actual path.

```bash
sudo cp systemd/recorder.service /etc/systemd/system/recorder.service
sudo systemctl daemon-reload
sudo systemctl enable recorder.service
sudo systemctl start recorder.service
```

Edit `Environment=PROJECT_HOME=/opt/recorder` in the service file to match your install location. This adjusts the working directory and script path.

Check logs with:
```bash
journalctl -u recorder.service -f
```

## Logging

`recorder.py` writes logs to `logs/recorder.log` and also prints to stdout. Set `log_level` to `DEBUG` for detailed command and file operation logs.

## Planned Features

- API for editing `config.json` via Web-GUI
- Status endpoint for recording state and disk usage
- Authenticated Web UI for improved usability and security
