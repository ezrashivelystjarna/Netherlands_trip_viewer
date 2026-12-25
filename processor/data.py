import json
from datetime import datetime
from typing import Any, Dict, Optional

from .media import DATA_FILE, LARGE_VIDEOS_FILE, NARRATIVE_FILE


def load_existing_data() -> Dict[str, Any]:
    if DATA_FILE.exists():
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if 'media' in data and isinstance(data['media'], list):
                return data
        except (json.JSONDecodeError, KeyError):
            pass
    return {'generated_at': '', 'media': []}


def save_data(data: Dict[str, Any]) -> None:
    data['generated_at'] = datetime.now().isoformat()
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_narrative() -> Optional[str]:
    if not NARRATIVE_FILE.exists():
        return None
    text = NARRATIVE_FILE.read_text(encoding='utf-8').strip()
    return text if text else None


def write_large_videos_file(filenames: list[str]) -> None:
    if not filenames:
        return
    with open(LARGE_VIDEOS_FILE, 'w', encoding='utf-8') as f:
        f.write('\n'.join(filenames) + '\n')
