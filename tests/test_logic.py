"""Test thuần logic, không cần database."""
import json
from datetime import datetime

from app.access import mask_email
from app.services import weather
from app.timeutil import utc_to_vn, vn_dt, vn_to_utc


def test_mask_email():
    assert mask_email('bob@test.com') == 'bo***@test.com'


def test_timezone_roundtrip():
    vn = datetime(2030, 1, 1, 7, 0)
    assert vn_to_utc(vn) == datetime(2030, 1, 1, 0, 0)
    assert utc_to_vn(vn_to_utc(vn)) == vn
    assert vn_dt(datetime(2030, 1, 1, 0, 0)) == '01/01/2030 07:00'
    assert vn_to_utc(None) is None


def test_weather_parses_and_caches(monkeypatch):
    weather.clear_cache()
    calls = []

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps({'current': {'temperature_2m': 31.5, 'weather_code': 0}}).encode()

    def fake(url, timeout=0):
        calls.append(url)
        return Resp()

    monkeypatch.setattr(weather, '_urlopen', fake)
    assert weather.fetch_weather(10.8, 106.7)['temperature'] == 31.5
    weather.fetch_weather(10.8, 106.7)
    assert len(calls) == 1


def test_weather_failure_returns_none(monkeypatch):
    weather.clear_cache()
    def boom(*a, **k): raise OSError('offline')
    monkeypatch.setattr(weather, '_urlopen', boom)
    assert weather.fetch_weather(1, 2) is None
