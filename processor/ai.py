import base64
import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import anthropic
except ImportError:
    anthropic = None

from .media import CLAUDE_MODEL

log = logging.getLogger("processor.ai")
_narrative_warning_shown = False

TAG_PROMPT = """Analyze this photo and return ONLY a JSON object with these fields:
{
  "scene_type": [list from: canal, street, market, waterfront, interior, transit, food, architecture, park],
  "urban_character": [list from: dense, open, residential, commercial, industrial],
  "scale": [list from: narrow, wide, human-scaled, monumental],
  "vibe": [list from: quiet, busy, historic, modern, gritty, polished],
  "human_presence": one of: none, low, medium, high,
  "theme_tags": [list of thematic tags found in the narrative context below],
  "draft_caption": "one sentence caption if a strong thematic connection exists, else null"
}

Return ONLY valid JSON. No markdown code fences, no explanation."""


def find_city_section(narrative_text: str, city_name: Optional[str]) -> str:
    if not narrative_text or not city_name:
        return narrative_text or ""

    lines = narrative_text.split('\n')
    city_lower = city_name.lower()
    heading_indices = []
    city_start = None

    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        is_heading = (stripped.isupper() and len(stripped) > 2) or city_lower in stripped.lower()
        if is_heading:
            heading_indices.append(i)
            if city_lower in stripped.lower() and city_start is None:
                city_start = i

    if city_start is None:
        return narrative_text

    city_end = len(lines)
    for h_idx in heading_indices:
        if h_idx > city_start:
            city_end = h_idx
            break

    return '\n'.join(lines[city_start:city_end]).strip()


def run_vision_analysis(display_image_path: str, city_name: Optional[str], narrative_text: Optional[str]) -> Optional[Dict[str, Any]]:
    global _narrative_warning_shown

    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        if not _narrative_warning_shown:
            log.warning("  ANTHROPIC_API_KEY not set — skipping AI vision analysis")
            _narrative_warning_shown = True
        return None

    if anthropic is None:
        log.warning("  anthropic package not installed — skipping AI analysis")
        return None

    try:
        with open(display_image_path, 'rb') as f:
            image_data = base64.standard_b64encode(f.read()).decode('utf-8')

        prompt = TAG_PROMPT
        if narrative_text:
            city_section = find_city_section(narrative_text, city_name)
            if city_section:
                prompt += f"\n\nNarrative context for {city_name}:\n{city_section}"
        elif not _narrative_warning_shown:
            log.warning("  narrative.txt is empty/missing — theme_tags and draft_caption will be skipped")
            _narrative_warning_shown = True

        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/jpeg",
                                "data": image_data,
                            },
                        },
                        {
                            "type": "text",
                            "text": prompt,
                        },
                    ],
                }
            ],
        )

        response_text = message.content[0].text.strip()
        if response_text.startswith('```'):
            response_text = re.sub(r'^```(?:json)?\s*', '', response_text)
            response_text = re.sub(r'\s*```$', '', response_text)

        return json.loads(response_text)
    except json.JSONDecodeError as e:
        log.warning(f"  AI returned invalid JSON: {e}")
        return None
    except Exception as e:
        log.warning(f"  AI vision analysis failed: {e}")
        return None
