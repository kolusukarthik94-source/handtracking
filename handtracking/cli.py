"""Command-line entry point for HandTrack."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from . import __version__
from .config import DEFAULT_MODEL_PATH, DEFAULT_OUTPUT_DIR, build_config
from .logging_config import set_log_level, setup_logging
from .model import ensure_model

logger = logging.getLogger(__name__)

_UNSET = object()
_CLI_CONFIG_DESTINATIONS: tuple[str, ...] = (
    "camera",
    "width",
    "height",
    "max_hands",
    "detection_confidence",
    "presence_confidence",
    "tracking_confidence",
    "smoothing_window",
    "model",
    "output_dir",
    "gestures",
    "no_mirror",
    "no_hud",
    "record",
    "log_level",
)
_OPTION_TO_FIELD: dict[str, str] = {
    "camera": "camera_index",
    "width": "width",
    "height": "height",
    "max_hands": "max_hands",
    "detection_confidence": "min_detection_confidence",
    "presence_confidence": "min_presence_confidence",
    "tracking_confidence": "min_tracking_confidence",
    "smoothing_window": "smoothing_window",
    "model": "model_path",
    "output_dir": "output_dir",
    "gestures": "gesture_config",
    "record": "record",
    "log_level": "log_level",
}


def _download_progress(written: int, total: int | None) -> None:
    if total:
        percent = min(100, written * 100 // total)
        print(f"\rModel download: {percent:3d}%", end="", flush=True)
    else:
        print(f"\rModel download: {written // 1024} KiB", end="", flush=True)


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(
        prog="handtracking",
        description=(
            "Real-time hand tracking, 21-point landmark visualization, and "
            "rule-based gesture recognition for webcams."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        epilog=(
            "Examples:\n"
            "  handtracking\n"
            "  handtracking --camera 1 --width 960 --height 540\n"
            "  handtracking --max-hands 1 --no-mirror\n"
            "  handtracking --gestures examples/custom_gestures.json\n"
            "  handtracking --config examples/config.json\n"
            "  handtracking --download-model\n"
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--camera", type=int, default=0, help="camera index")
    parser.add_argument("--width", type=int, default=1280, help="requested capture width")
    parser.add_argument("--height", type=int, default=720, help="requested capture height")
    parser.add_argument(
        "--max-hands",
        type=int,
        choices=(1, 2),
        default=2,
        help="maximum number of hands to track",
    )
    parser.add_argument(
        "--detection-confidence",
        type=float,
        default=0.5,
        help="minimum hand detection confidence",
    )
    parser.add_argument(
        "--presence-confidence",
        type=float,
        default=0.5,
        help="minimum hand presence confidence",
    )
    parser.add_argument(
        "--tracking-confidence",
        type=float,
        default=0.5,
        help="minimum landmark tracking confidence",
    )
    parser.add_argument(
        "--smoothing-window",
        type=int,
        default=5,
        help="frames used by the gesture majority vote",
    )
    parser.add_argument(
        "--model",
        type=Path,
        default=DEFAULT_MODEL_PATH,
        help="path to the MediaPipe hand_landmarker.task bundle",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="directory for screenshots and recordings",
    )
    parser.add_argument(
        "--gestures",
        type=Path,
        default=None,
        metavar="PATH",
        help="JSON file with custom gesture definitions (default: built-in rules)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        metavar="PATH",
        help="JSON configuration file; command-line options override file values",
    )
    parser.add_argument("--no-mirror", action="store_true", help="disable the selfie-view mirror")
    parser.add_argument("--no-hud", action="store_true", help="hide the status panel")
    parser.add_argument("--record", action="store_true", help="start recording immediately")
    parser.add_argument(
        "--download-model",
        action="store_true",
        help="download the model bundle and exit",
    )
    parser.add_argument(
        "--force-download",
        action="store_true",
        help="re-download the model even when a usable bundle exists",
    )
    parser.add_argument(
        "--log-level",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
        default="INFO",
        help="logging verbosity",
    )
    return parser


def _explicit_destinations(
    parser: argparse.ArgumentParser,
    argv: list[str] | None,
) -> set[str]:
    """Return the configurable options that were explicitly supplied on the command line."""
    namespace = argparse.Namespace(
        **{destination: _UNSET for destination in _CLI_CONFIG_DESTINATIONS}
    )
    parser.parse_args(argv, namespace=namespace)
    return {
        destination
        for destination in _CLI_CONFIG_DESTINATIONS
        if getattr(namespace, destination) is not _UNSET
    }


def _cli_overrides(
    args: argparse.Namespace,
    explicit: set[str],
) -> dict[str, object]:
    overrides: dict[str, object] = {}
    for destination, field in _OPTION_TO_FIELD.items():
        if destination in explicit:
            overrides[field] = getattr(args, destination)
    if "no_mirror" in explicit:
        overrides["mirror"] = not args.no_mirror
    if "no_hud" in explicit:
        overrides["show_hud"] = not args.no_hud
    return overrides


def main(argv: list[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(args.log_level)
    effective_log_level = args.log_level

    try:
        explicit = _explicit_destinations(parser, argv)
        config = build_config(args.config, overrides=_cli_overrides(args, explicit))
        effective_log_level = config.log_level
        set_log_level(effective_log_level)

        if args.download_model:
            model_path = ensure_model(
                config.model_path,
                force=args.force_download,
                progress=_download_progress,
            )
            print()
            print(f"Model ready: {model_path}")
            return 0

        from .app import run

        run(config)
        return 0
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        return 130
    except (OSError, RuntimeError, ValueError) as exc:
        logger.error("%s", exc)
        if effective_log_level == "DEBUG":
            logger.exception("Details")
        return 1
    except Exception as exc:
        logger.error("Unexpected error: %s", exc)
        if effective_log_level == "DEBUG":
            logger.exception("Details")
        return 1
