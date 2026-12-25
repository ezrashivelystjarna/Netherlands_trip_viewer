import logging
import re
from pathlib import Path
from typing import Optional, Tuple

from .media import VIDEO_DIR, THUMB_DIR, VIDEO_MAX_HEIGHT, LARGE_VIDEO_THRESHOLD, THUMB_SIZE

try:
    import ffmpeg as ffmpeg_lib
except ImportError:
    ffmpeg_lib = None

log = logging.getLogger("processor.video")


def extract_video_metadata(filepath: Path) -> Tuple[Optional[Tuple[float, float]], Optional["datetime"]]:
    if ffmpeg_lib is None:
        log.warning("  ffmpeg-python not available; skipping video metadata extraction")
        return None, None

    gps = None
    timestamp = None

    try:
        probe = ffmpeg_lib.probe(str(filepath))
        fmt_tags = probe.get('format', {}).get('tags', {})
        location_str = fmt_tags.get('com.apple.quicktime.location.ISO6709', '')
        if not location_str:
            for stream in probe.get('streams', []):
                stags = stream.get('tags', {})
                location_str = stags.get('com.apple.quicktime.location.ISO6709', '')
                if location_str:
                    break

        if location_str:
            match = re.match(r'([+-][\d.]+)([+-][\d.]+)', location_str)
            if match:
                lat = float(match.group(1))
                lng = float(match.group(2))
                if -90 <= lat <= 90 and -180 <= lng <= 180:
                    gps = (round(lat, 6), round(lng, 6))

        creation_time = fmt_tags.get('creation_time', '')
        if not creation_time:
            for stream in probe.get('streams', []):
                creation_time = stream.get('tags', {}).get('creation_time', '')
                if creation_time:
                    break

        if creation_time:
            for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
                try:
                    from datetime import datetime
                    timestamp = datetime.strptime(creation_time, fmt)
                    break
                except ValueError:
                    continue
    except Exception as e:
        log.warning(f"  Could not read video metadata from {filepath.name}: {e}")

    return gps, timestamp


def reencode_video(src_path: Path, base_name: str) -> Tuple[Optional[str], bool]:
    if ffmpeg_lib is None:
        log.error("  ffmpeg-python not installed — cannot process video")
        return None, False

    output_path = VIDEO_DIR / f"{base_name}.mp4"
    try:
        probe = ffmpeg_lib.probe(str(src_path))
        video_stream = next((s for s in probe['streams'] if s['codec_type'] == 'video'), None)

        vf_filter = None
        if video_stream:
            height = int(video_stream.get('height', 0))
            if height > VIDEO_MAX_HEIGHT:
                vf_filter = f"scale=-2:{VIDEO_MAX_HEIGHT}"

        inp = ffmpeg_lib.input(str(src_path))
        kwargs = {
            'vcodec': 'libx264',
            'acodec': 'aac',
            'movflags': '+faststart',
            'preset': 'medium',
            'crf': '23',
        }
        if vf_filter:
            kwargs['vf'] = vf_filter

        (
            inp
            .output(str(output_path), **kwargs)
            .overwrite_output()
            .run(quiet=True)
        )

        file_size = output_path.stat().st_size
        is_oversized = file_size > LARGE_VIDEO_THRESHOLD
        return output_path.as_posix(), is_oversized
    except Exception as e:
        log.error(f"  Video re-encoding failed for {src_path.name}: {e}")
        return None, False


def extract_video_thumbnail(src_path: Path, base_name: str) -> Optional[str]:
    if ffmpeg_lib is None:
        return None

    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    thumb_out = THUMB_DIR / f"{base_name}.jpg"
    try:
        (
            ffmpeg_lib
            .input(str(src_path), ss='0')
            .output(str(thumb_out), vframes=1, vf=f'scale={THUMB_SIZE}:-1')
            .overwrite_output()
            .run(quiet=True)
        )
        return thumb_out.as_posix()
    except Exception as e:
        log.warning(f"  Thumbnail extraction failed for {src_path.name}: {e}")
        return None
