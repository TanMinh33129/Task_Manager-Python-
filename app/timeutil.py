"""Giờ trong CSDL là UTC (naive). Người dùng nhập/xem theo giờ Việt Nam (UTC+7)."""
from datetime import datetime, timedelta, timezone

VN_OFFSET = timedelta(hours=7)


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def vn_to_utc(dt):
    """Giờ VN (từ form) -> UTC để lưu."""
    return None if dt is None else dt - VN_OFFSET


def utc_to_vn(dt):
    return None if dt is None else dt + VN_OFFSET


def to_naive_utc(dt):
    """Datetime có hoặc không tzinfo -> UTC naive (naive được coi là UTC)."""
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def vn_dt(dt, fmt='%d/%m/%Y %H:%M'):
    """Jinja filter: hiển thị datetime UTC theo giờ Việt Nam."""
    return '' if dt is None else (dt + VN_OFFSET).strftime(fmt)
