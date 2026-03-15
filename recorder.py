#!/usr/bin/env python3
import json
import logging
import signal
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

CONFIG_PATH = Path(__file__).with_name("config.json")
RECORDING_PREFIX = "autorecord_"
current_process: Optional[subprocess.Popen] = None
stop_requested = False
segment_interrupted = False
signal_count = 0


def handle_termination_signal(signum: int, frame: Any) -> None:
    global stop_requested, segment_interrupted, signal_count
    stop_requested = True
    signal_count += 1
    if current_process and current_process.poll() is None:
        logging.info("Stopping current segment because signal %s was received", signum)
        segment_interrupted = True
        if signal_count == 1:
            # Always try graceful finalization first.
            current_process.send_signal(signal.SIGINT)
        else:
            # If another stop signal arrives, force termination.
            current_process.send_signal(signal.SIGTERM)


def setup_signal_handlers() -> None:
    signal.signal(signal.SIGINT, handle_termination_signal)
    signal.signal(signal.SIGTERM, handle_termination_signal)


def execute_segment(command: List[str]) -> int:
    global current_process
    current_process = subprocess.Popen(command)
    try:
        return current_process.wait()
    finally:
        current_process = None


def load_config(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return data


def parse_non_negative_float(config: Dict[str, Any], key: str, default: float) -> float:
    raw_value = config.get(key, default)
    try:
        value = float(raw_value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid '{key}': {raw_value!r}. Must be a non-negative number.") from exc
    if value < 0:
        raise ValueError(f"Invalid '{key}': {raw_value!r}. Must be non-negative.")
    return value


def parse_non_negative_int(config: Dict[str, Any], key: str, default: int) -> int:
    raw_value = config.get(key, default)
    try:
        value = int(raw_value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid '{key}': {raw_value!r}. Must be a non-negative integer.") from exc
    if value < 0:
        raise ValueError(f"Invalid '{key}': {raw_value!r}. Must be non-negative.")
    return value


def build_command(config: Dict[str, Any], output_path: Path) -> List[str]:
    cmd = ["rpicam-vid", "--libav-format", "mpegts", "--output", str(output_path)]

    for key, flag in (
        ("width", "--width"),
        ("height", "--height"),
        ("framerate", "--framerate"),
        ("bitrate", "--bitrate"),
        ("codec", "--codec"),
        ("profile", "--profile"),
    ):
        value = config.get(key)
        if value is not None:
            cmd.extend([flag, str(value)])

    segment_minutes = parse_non_negative_float(config, "segment_minutes", 0)
    if segment_minutes > 0:
        duration_seconds = max(1, int(segment_minutes * 60))
        cmd.extend(["-t", f"{duration_seconds}s"])

    extra_args = config.get("extra_args") or []
    for arg in ensure_flat_list(extra_args):
        cmd.append(str(arg))

    return cmd


def ensure_flat_list(values: Iterable[Any]) -> List[Any]:
    flattened: List[Any] = []
    for entry in values:
        if isinstance(entry, list):
            flattened.extend(entry)
        else:
            flattened.append(entry)
    return flattened


def list_recording_files(storage_dir: Path, extension: str) -> List[Path]:
    pattern = f"{RECORDING_PREFIX}*.{extension.lstrip('.')}"
    candidates = list(storage_dir.glob(pattern))
    files_with_mtime = []
    for candidate in candidates:
        try:
            files_with_mtime.append((candidate.stat().st_mtime, candidate))
        except OSError as exc:
            logging.warning("Could not stat %s: %s", candidate.name, exc)
    files_with_mtime.sort(key=lambda entry: entry[0], reverse=True)
    return [entry[1] for entry in files_with_mtime]


def prune_old_files(storage_dir: Path, retention_generations: int, extension: str) -> None:
    if retention_generations <= 0:
        return
    files = list_recording_files(storage_dir, extension)
    for old_file in files[retention_generations:]:
        try:
            old_file.unlink()
            logging.info("Removed expired file %s", old_file.name)
        except OSError as exc:
            logging.warning("Could not remove %s: %s", old_file.name, exc)


def prepare_storage_dir(path: str) -> Path:
    storage = Path(path).expanduser().resolve()
    storage.mkdir(parents=True, exist_ok=True)
    return storage


def configure_logging(level_name: str) -> None:
    level = getattr(logging, level_name.upper(), logging.INFO)
    logs_dir = Path("logs").resolve()
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "recorder.log"
    logging.basicConfig(
        level=level,
        format="[%(asctime)s] %(levelname)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def main() -> None:
    global stop_requested, segment_interrupted, signal_count
    config = load_config(CONFIG_PATH)
    configure_logging(config.get("log_level", "INFO"))

    storage_dir = prepare_storage_dir(config["storage_path"])
    try:
        retention_generations = parse_non_negative_int(config, "retention_generations", 0)
        # Validate early so configuration issues fail fast with a clear log.
        parse_non_negative_float(config, "segment_minutes", 0)
    except ValueError as exc:
        logging.error("Configuration error: %s", exc)
        return
    extension = "ts"

    logging.info("Recorder starting, writing to %s", storage_dir)

    # Run an initial cleanup so generation-based retention also applies
    # when segment duration is unlimited and the process does not rotate files.
    prune_old_files(storage_dir, retention_generations, extension)

    setup_signal_handlers()
    stop_requested = False
    segment_interrupted = False
    signal_count = 0
    try:
        while not stop_requested:
            segment_interrupted = False
            prune_old_files(storage_dir, retention_generations, extension)
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            output = storage_dir / f"{RECORDING_PREFIX}{timestamp}.{extension}"
            command = build_command(config, output)
            logging.info("Starting segment %s", output.name)
            return_code = execute_segment(command)
            if stop_requested:
                if segment_interrupted:
                    if signal_count == 1:
                        logging.info("Interrupted segment is kept as %s", output.name)
                    else:
                        logging.info("Interrupted segment is kept as %s (may be incomplete)", output.name)
                break
            if return_code != 0:
                logging.error("Recording segment failed with exit code %s", return_code)
                time.sleep(5)
                continue

    except KeyboardInterrupt:
        logging.info("Stopping recorder due to user interrupt")
        stop_requested = True
    finally:
        logging.info("Recorder shutting down")


if __name__ == "__main__":
    main()
