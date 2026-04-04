# Raspberry Pi Auto Recorder

[日本語](README_ja.md)

A simple system for continuous video recording with a Raspberry Pi camera module

## Requirements

- `rpicam-vid` available
- Python 3.11 or later

## Configuration

**config.json**

| Key                    | Description                                                           |
| ----------------------- | --------------------------------------------------------------------- |
| `storage_path`          | Directory to store recorded files (created automatically)             |
| `segment_minutes`       | Recording duration per file in minutes. 0 = unlimited                 |
| `retention_generations` | Number of latest files to keep                                        |
| `width` / `height`      | Recording resolution (e.g. 1920x1080 or 4056x3040)                    |
| `framerate`             | Framerate (e.g. 30)                                                   |
| `bitrate`               | Output bitrate (if omitted, encoder decides)                          |
| `codec` / `profile`     | Codec/profile for `rpicam-vid` (e.g. `h264` / `video`)                |
| `extra_args`            | Additional CLI arguments.                                             |
| `log_level`             | Log level                                                             |

※ Output format is fixed to MPEG-TS (.ts)

## Usage

```bash
python3 recorder.py
```

## Verification

Run the following command and confirm that a .ts file is saved in the output directory

```bash
timeout 5 python3 recorder.py
```

## Auto-start Configuration

Run the script to register the systemd service:

```bash
bash setup-systemd.sh
```

After service registration, enable auto-start:

```bash
sudo systemctl start recorder.service
sudo systemctl enable recorder.service
```

## Logging

Logs are written to logs/recorder.log
Log level can be set in config.json

- `DEBUG`
- `INFO`
- `WARNING`
- `ERROR`
