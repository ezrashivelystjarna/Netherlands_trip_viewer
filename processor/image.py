import logging
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image, ExifTags

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pillow_heif = None

try:
    import piexif
except ImportError:
    piexif = None

from .media import DISPLAY_DIR, THUMB_DIR, DISPLAY_MAX_SIZE, THUMB_SIZE, JPEG_QUALITY

log = logging.getLogger("processor.image")


def _to_float(val) -> float:
    if isinstance(val, tuple) and len(val) == 2:
        return val[0] / val[1] if val[1] != 0 else 0.0
    if isinstance(val, (int, float)):
        return float(val)
    try:
        return float(val)
    except (TypeError, ValueError):
        return 0.0


def _dms_to_decimal(dms, ref) -> float:
    d = _to_float(dms[0])
    m = _to_float(dms[1])
    s = _to_float(dms[2])
    decimal = d + m / 60.0 + s / 3600.0
    if ref in ('S', 'W', b'S', b'W'):
        decimal = -decimal
    return round(decimal, 6)


def extract_image_gps(filepath: Path) -> Optional[Tuple[float, float]]:
    try:
        with Image.open(filepath) as img:
            try:
                exif = img.getexif()
                if exif:
                    gps_ifd = exif.get_ifd(ExifTags.IFD.GPSInfo)
                    if gps_ifd and 2 in gps_ifd and 4 in gps_ifd:
                        lat_ref = gps_ifd.get(1, 'N')
                        lat_dms = gps_ifd[2]
                        lng_ref = gps_ifd.get(3, 'E')
                        lng_dms = gps_ifd[4]
                        lat = _dms_to_decimal(lat_dms, lat_ref)
                        lng = _dms_to_decimal(lng_dms, lng_ref)
                        if -90 <= lat <= 90 and -180 <= lng <= 180:
                            return (lat, lng)
            except Exception:
                pass

            if piexif is not None:
                try:
                    exif_bytes = img.info.get('exif', b'')
                    if exif_bytes:
                        exif_dict = piexif.load(exif_bytes)
                        gps_data = exif_dict.get('GPS', {})
                        if piexif.GPSIFD.GPSLatitude in gps_data and piexif.GPSIFD.GPSLongitude in gps_data:
                            lat_ref = gps_data.get(piexif.GPSIFD.GPSLatitudeRef, b'N')
                            lat_dms = gps_data[piexif.GPSIFD.GPSLatitude]
                            lng_ref = gps_data.get(piexif.GPSIFD.GPSLongitudeRef, b'E')
                            lng_dms = gps_data[piexif.GPSIFD.GPSLongitude]
                            if isinstance(lat_ref, bytes):
                                lat_ref = lat_ref.decode()
                            if isinstance(lng_ref, bytes):
                                lng_ref = lng_ref.decode()
                            lat = _dms_to_decimal(lat_dms, lat_ref)
                            lng = _dms_to_decimal(lng_dms, lng_ref)
                            if -90 <= lat <= 90 and -180 <= lng <= 180:
                                return (lat, lng)
                except Exception:
                    pass
    except Exception as e:
        log.warning(f"  Could not read EXIF from {filepath.name}: {e}")
    return None


def extract_image_timestamp(filepath: Path) -> Optional[datetime]:
    try:
        with Image.open(filepath) as img:
            exif = img.getexif()
            if not exif:
                return None

            for tag_id in (36867, 36868, 306):
                val = exif.get(tag_id)
                if val:
                    try:
                        return datetime.strptime(str(val), "%Y:%m:%d %H:%M:%S")
                    except ValueError:
                        continue

            if piexif is not None:
                try:
                    exif_bytes = img.info.get('exif', b'')
                    if exif_bytes:
                        exif_dict = piexif.load(exif_bytes)
                        exif_ifd = exif_dict.get('Exif', {})
                        for tag_id in (piexif.ExifIFD.DateTimeOriginal, piexif.ExifIFD.DateTimeDigitized):
                            val = exif_ifd.get(tag_id)
                            if val:
                                val_str = val.decode() if isinstance(val, bytes) else str(val)
                                return datetime.strptime(val_str, "%Y:%m:%d %H:%M:%S")
                except Exception:
                    pass
    except Exception as e:
        log.warning(f"  Could not read timestamp from {filepath.name}: {e}")
    return None


def optimize_image(filepath: Path, base_name: str) -> Tuple[str, str]:
    DISPLAY_DIR.mkdir(parents=True, exist_ok=True)
    THUMB_DIR.mkdir(parents=True, exist_ok=True)

    display_path = DISPLAY_DIR / f"{base_name}.jpg"
    thumb_path = THUMB_DIR / f"{base_name}.jpg"

    with Image.open(filepath) as img:
        img = img.convert('RGB')
        img.thumbnail((DISPLAY_MAX_SIZE, DISPLAY_MAX_SIZE), Image.LANCZOS)
        img.save(display_path, 'JPEG', quality=JPEG_QUALITY, optimize=True)

    with Image.open(filepath) as thumb_img:
        thumb_img = thumb_img.convert('RGB')
        thumb_img.thumbnail((THUMB_SIZE, THUMB_SIZE), Image.LANCZOS)
        thumb_img.save(thumb_path, 'JPEG', quality=JPEG_QUALITY, optimize=True)

    return display_path.as_posix(), thumb_path.as_posix()
