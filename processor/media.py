from pathlib import Path
from typing import List

SUPPORTED_PHOTO_EXTS = {'.jpg', '.jpeg', '.png', '.heic'}
SUPPORTED_VIDEO_EXTS = {'.mov', '.mp4'}

MEDIA_DIR = Path("media-originals")
DISPLAY_DIR = Path("images/display")
THUMB_DIR = Path("images/thumbs")
VIDEO_DIR = Path("video")
DATA_FILE = Path("data.json")
LARGE_VIDEOS_FILE = Path("large_videos.txt")
NARRATIVE_FILE = Path("narrative.txt")

DISPLAY_MAX_SIZE = 2400
THUMB_SIZE = 400
JPEG_QUALITY = 85
VIDEO_MAX_HEIGHT = 1080
LARGE_VIDEO_THRESHOLD = 23 * 1024 * 1024

NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
NOMINATIM_DELAY = 1.1
USER_AGENT = "NLScoutingGallery/1.0 (processing script)"

CLAUDE_MODEL = "claude-sonnet-4-20250514"


def get_media_files() -> List[Path]:
    """Return sorted supported media files from MEDIA_DIR."""
    if not MEDIA_DIR.exists():
        return []

    files = []
    for entry in sorted(MEDIA_DIR.iterdir()):
        if not entry.is_file():
            continue
        ext = entry.suffix.lower()
        if ext in SUPPORTED_PHOTO_EXTS or ext in SUPPORTED_VIDEO_EXTS:
            files.append(entry)
    return files


def get_time_of_day(hour: int) -> str:
    """Return a simple time-of-day label for a timestamp hour."""
    if hour < 6:
        return "night"
    if hour < 12:
        return "morning"
    if hour < 17:
        return "afternoon"
    if hour < 21:
        return "evening"
    return "night"
