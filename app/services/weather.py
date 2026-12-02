"""Tích hợp API bên ngoài bằng urllib (Chương 9): thời tiết từ Open-Meteo (miễn phí, không cần khóa)."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

API_URL = 'https://api.open-meteo.com/v1/forecast'
_urlopen = urllib.request.urlopen   # tách ra để test thay bằng bản giả
_cache = {}

WMO_CODES = {
    0: 'Trời quang', 1: 'Ít mây', 2: 'Có mây', 3: 'Nhiều mây',
    45: 'Sương mù', 48: 'Sương mù',
    51: 'Mưa phùn', 53: 'Mưa phùn', 55: 'Mưa phùn',
    61: 'Mưa nhỏ', 63: 'Mưa', 65: 'Mưa to',
    80: 'Mưa rào', 81: 'Mưa rào', 82: 'Mưa rào to',
    95: 'Dông', 96: 'Dông kèm mưa đá', 99: 'Dông kèm mưa đá',
}


def describe(code):
    return WMO_CODES.get(code, 'Không rõ')


def fetch_weather(lat, lon, timeout=4, ttl=600):
    """Trả về {'temperature', 'description', 'code'} hoặc None nếu gọi API thất bại. Có cache ttl giây."""
    key = (round(lat, 2), round(lon, 2))
    now = time.time()
    cached = _cache.get(key)
    if cached and now - cached[0] < ttl:
        return dict(cached[1])

    query = urllib.parse.urlencode({
        'latitude': lat, 'longitude': lon,
        'current': 'temperature_2m,weather_code',
        'timezone': 'Asia/Ho_Chi_Minh',
    })
    request = urllib.request.Request(f'{API_URL}?{query}', headers={'User-Agent': 'TaskManager/1.0'})
    try:
        with _urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode('utf-8'))
        current = payload['current']
        data = {
            'temperature': current['temperature_2m'],
            'code': current['weather_code'],
            'description': describe(current['weather_code']),
        }
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, TypeError):
        return None
    _cache[key] = (now, data)
    return dict(data)


def clear_cache():
    _cache.clear()
