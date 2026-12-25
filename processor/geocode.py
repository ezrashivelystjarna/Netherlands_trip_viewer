import logging
import time
from typing import Dict

import requests

from .media import NOMINATIM_URL, NOMINATIM_DELAY, USER_AGENT

log = logging.getLogger("processor.geocode")
_last_geocode_time = 0.0


def reverse_geocode(lat: float, lng: float) -> Dict[str, str]:
    global _last_geocode_time
    if _last_geocode_time:
        delta = time.time() - _last_geocode_time
        if delta < NOMINATIM_DELAY:
            time.sleep(NOMINATIM_DELAY - delta)

    params = {
        'format': 'jsonv2',
        'lat': lat,
        'lon': lng,
        'addressdetails': 1,
    }
    headers = {'User-Agent': USER_AGENT}
    try:
        response = requests.get(NOMINATIM_URL, params=params, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        address = data.get('address', {})
        city = address.get('city') or address.get('town') or address.get('village') or address.get('municipality')
        neighborhood = address.get('neighbourhood') or address.get('suburb') or address.get('quarter')
        street = address.get('road') or address.get('pedestrian') or address.get('path')
        return {
            'city': city,
            'neighborhood': neighborhood,
            'street': street,
        }
    except Exception as e:
        log.warning(f"  Reverse geocode failed: {e}")
        return {'city': None, 'neighborhood': None, 'street': None}
    finally:
        _last_geocode_time = time.time()
