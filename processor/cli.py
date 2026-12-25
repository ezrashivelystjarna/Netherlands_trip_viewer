import argparse
import logging
import sys
from pathlib import Path
from typing import Dict, Optional

from dotenv import load_dotenv
from .ai import run_vision_analysis
from .data import load_existing_data, load_narrative, save_data, write_large_videos_file
from .geocode import reverse_geocode
from .image import extract_image_gps, extract_image_timestamp, optimize_image
from .media import (DATA_FILE, DISPLAY_DIR, LARGE_VIDEO_THRESHOLD, LARGE_VIDEOS_FILE, MEDIA_DIR,
                    THUMB_DIR, VIDEO_DIR, get_media_files, get_time_of_day)
from .video import extract_video_metadata, extract_video_thumbnail, reencode_video

log = logging.getLogger("processor")


def process_single_file(filepath: Path, narrative_text: Optional[str]) -> Optional[tuple[Dict, bool]]:
    ext = filepath.suffix.lower()
    is_video = ext in {'.mov', '.mp4'}
    base_name = filepath.stem
    media_type = "video" if is_video else "photo"

    log.info(f"  Type: {media_type} | Ext: {ext}")

    if is_video:
        gps, timestamp = extract_video_metadata(filepath)
    else:
        gps = extract_image_gps(filepath)
        timestamp = extract_image_timestamp(filepath)

    if gps:
        log.info(f"  GPS: {gps[0]}, {gps[1]}")
    else:
        log.warning("  No GPS data found")

    if timestamp:
        log.info(f"  Timestamp: {timestamp}")
    else:
        log.warning("  No timestamp found")

    geo = {'city': None, 'neighborhood': None, 'street': None}
    if gps:
        geo = reverse_geocode(gps[0], gps[1])
        log.info(f"  Geocoded: {geo['city']} / {geo['neighborhood']} / {geo['street']}")

    display_src = None
    thumb_src = None
    video_src = None
    is_oversized = False

    if is_video:
        log.info("  Re-encoding video...")
        video_result, is_oversized = reencode_video(filepath, base_name)
        if not video_result:
            log.error("  Video encoding failed")
            return None
        video_src = video_result
        log.info(f"  Video encoded → {video_result}")

        thumb = extract_video_thumbnail(filepath, base_name)
        if thumb:
            thumb_src = thumb
            log.info(f"  Thumbnail → {thumb}")

        if is_oversized:
            log.warning(f"  ⚠ Video exceeds {LARGE_VIDEO_THRESHOLD // (1024*1024)}MB threshold!")
    else:
        log.info("  Optimizing image...")
        display_path, thumb_path = optimize_image(filepath, base_name)
        display_src = display_path
        thumb_src = thumb_path
        log.info(f"  Display → {display_path}")
        log.info(f"  Thumbnail → {thumb_path}")

    ai_result = None
    if not is_video and display_src:
        log.info("  Running AI vision analysis...")
        ai_result = run_vision_analysis(display_src, geo.get('city'), narrative_text)
        if ai_result:
            log.info("  AI tags received ✓")
        else:
            log.info("  AI tags skipped / failed")

    tags = {
        "scene_type": [],
        "urban_character": [],
        "scale": [],
        "vibe": [],
        "human_presence": ""
    }
    theme_tags = []
    draft_caption = None

    if ai_result:
        tags["scene_type"] = ai_result.get("scene_type", [])
        tags["urban_character"] = ai_result.get("urban_character", [])
        tags["scale"] = ai_result.get("scale", [])
        tags["vibe"] = ai_result.get("vibe", [])
        tags["human_presence"] = ai_result.get("human_presence", "")
        theme_tags = ai_result.get("theme_tags", [])
        draft_caption = ai_result.get("draft_caption")

    entry = {
        "id": base_name,
        "filename": filepath.name,
        "media_type": media_type,
        "city": geo.get('city'),
        "neighborhood": geo.get('neighborhood'),
        "street": geo.get('street'),
        "date": timestamp.strftime("%Y-%m-%d") if timestamp else None,
        "time_of_day": get_time_of_day(timestamp.hour) if timestamp else None,
        "gps": {"lat": gps[0], "lng": gps[1]} if gps else None,
        "tags": tags,
        "theme_tags": theme_tags,
        "draft_caption": draft_caption,
        "author_caption": None,
        "thumbnail": thumb_src,
        "display_src": display_src,
    }
    if is_video:
        entry["video_src"] = video_src

    return entry, is_oversized


def main() -> None:
    parser = argparse.ArgumentParser(description="NL Scouting Gallery — Media Processor")
    parser.add_argument('--force', action='store_true', help='Reprocess all files, ignoring existing data.json')
    parser.add_argument('--file', type=str, default=None, help='Reprocess a single file by name (e.g. IMG_1200.HEIC)')
    parser.add_argument('--ai-only', action='store_true', help='Re-run AI tagging only for existing entries with empty tags')
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        datefmt='%H:%M:%S'
    )

    log.info("=" * 60)
    load_dotenv()

    log.info("NL Scouting Gallery — Processing Script")
    log.info("=" * 60)

    DISPLAY_DIR.mkdir(parents=True, exist_ok=True)
    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)

    existing_data = load_existing_data()
    existing_ids = {entry['id'] for entry in existing_data.get('media', [])}

    if args.ai_only:
        log.info("--ai-only flag: re-running AI tagging for entries with empty tags")
        narrative_text = load_narrative()
        if narrative_text:
            log.info(f"Loaded narrative.txt ({len(narrative_text)} chars)")
        else:
            log.warning("narrative.txt is empty or missing — theme tags and captions will be limited")

        media = existing_data.get('media', [])
        updated = 0
        for entry in media:
            if entry['media_type'] == 'video':
                continue
            if entry.get('tags', {}).get('scene_type') or entry.get('theme_tags') or entry.get('draft_caption'):
                continue  # Already has AI data
            display_src = entry.get('display_src')
            if not display_src:
                continue
            log.info(f"Re-running AI for {entry['id']}...")
            city = entry.get('city')
            ai_result = run_vision_analysis(display_src, city, narrative_text)
            if ai_result:
                entry['tags']['scene_type'] = ai_result.get("scene_type", [])
                entry['tags']['urban_character'] = ai_result.get("urban_character", [])
                entry['tags']['scale'] = ai_result.get("scale", [])
                entry['tags']['vibe'] = ai_result.get("vibe", [])
                entry['tags']['human_presence'] = ai_result.get("human_presence", "")
                entry['theme_tags'] = ai_result.get("theme_tags", [])
                entry['draft_caption'] = ai_result.get("draft_caption")
                updated += 1
                log.info("  AI tags updated ✓")
            else:
                log.info("  AI failed")
            # Save after each update
            save_data(existing_data)
        log.info(f"AI-only update complete: {updated} entries updated")
        return

    if args.force:
        log.info("--force flag: reprocessing ALL files")
        existing_ids = set()
    elif args.file:
        log.info(f"--file flag: processing only '{args.file}'")

    narrative_text = load_narrative()
    if narrative_text:
        log.info(f"Loaded narrative.txt ({len(narrative_text)} chars)")
    else:
        log.warning("narrative.txt is empty or missing — theme tags and captions will be limited")

    all_files = get_media_files()
    log.info(f"Found {len(all_files)} media files in {MEDIA_DIR}/")

    if args.file:
        target_name = args.file
        all_files = [f for f in all_files if f.name == target_name]
        if not all_files:
            log.error(f"File '{target_name}' not found in {MEDIA_DIR}/")
            sys.exit(1)
        existing_ids.discard(Path(target_name).stem)

    processed = 0
    skipped = 0
    errors = 0
    oversized = 0
    oversized_files = []

    total = len(all_files)
    for idx, filepath in enumerate(all_files, 1):
        base_name = filepath.stem
        if base_name in existing_ids:
            log.info(f"[{idx}/{total}] Skipping {filepath.name} (already processed)")
            skipped += 1
            continue

        log.info(f"[{idx}/{total}] Processing {filepath.name}...")
        result = process_single_file(filepath, narrative_text)
        if result is None:
            errors += 1
            continue

        entry, is_oversize = result
        processed += 1
        if is_oversize:
            oversized += 1
            oversized_files.append(filepath.name)

        existing_media = existing_data.get('media', [])
        replaced = False
        for i, existing_entry in enumerate(existing_media):
            if existing_entry['id'] == entry['id']:
                existing_media[i] = entry
                replaced = True
                break
        if not replaced:
            existing_media.append(entry)
        existing_data['media'] = existing_media

    save_data(existing_data)
    log.info(f"\nWrote {DATA_FILE} ({len(existing_data['media'])} entries)")

    write_large_videos_file(oversized_files)
    if oversized_files:
        log.info(f"Wrote {LARGE_VIDEOS_FILE} ({len(oversized_files)} files)")

    log.info("")
    log.info("=" * 60)
    log.info("PROCESSING COMPLETE")
    log.info(f"  Processed:        {processed}")
    log.info(f"  Skipped:          {skipped}")
    log.info(f"  Errors:           {errors}")
    log.info(f"  Oversized videos: {oversized}")
    log.info("=" * 60)
