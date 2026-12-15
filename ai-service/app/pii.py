"""Masks what must not leave the company before text is sent to an outside LLM.

Law 91/2025/QH15 on personal data: send only what the purpose needs. An IT
ticket is written freely, so it may hold an e-mail, a phone number, a password
or the address of an internal machine; none of them helps explain an error.
The backend has its own masker for the AI audit log (PiiMasker.java).
"""
from __future__ import annotations

import re

from app.config import settings

# Order matters: an e-mail goes before the host name inside it, an address
# before the digits inside it.
_SECRET = re.compile(
    r"(?i)\b(mật khẩu|mat khau|password|passwd|pwd|pass|mk|otp|pin|token|api[ _-]?key)"
    r"(\s*(?:mới|cũ|tạm)?\s*(?:là|la|is|:|=)\s*)(\S+)"
)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_SHARE = re.compile(r"\\\\[\w.-]+(?:\\[^\s\\]+)*")
_IP = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?::\d{2,5})?(?![\d.])")
_HOST = re.compile(
    r"(?i)\b[\w-]+(?:\.[\w-]+)*\.(?:local|lan|internal|intranet|corp)\b"
    r"|\b(?:srv|server|dc|db|ad|app|web|file|mail)-[a-z0-9-]*\d[a-z0-9-]*\b"
)
_PHONE = re.compile(r"(?<!\d)(?:\+84|0)(?:[\s.]?\d){9,10}(?!\d)")
_ID_NUMBER = re.compile(r"(?<!\d)\d{9}(?:\d{1,10})?(?!\d)")


def _company_host() -> re.Pattern:
    domains = [re.escape(item.strip()) for item in settings.INTERNAL_DOMAINS.split(",") if item.strip()]
    return re.compile(r"(?i)\b(?:[\w-]+\.)*(?:" + "|".join(domains) + r")\b") if domains else re.compile(r"(?!)")


def mask(text: str) -> str:
    masked = _SECRET.sub(lambda match: f"{match.group(1)}{match.group(2)}[đã ẩn]", text or "")
    masked = _EMAIL.sub("[email]", masked)
    masked = _SHARE.sub("[thư mục mạng]", masked)
    masked = _IP.sub("[địa chỉ IP]", masked)
    masked = _company_host().sub("[tên miền nội bộ]", masked)
    masked = _HOST.sub("[máy chủ nội bộ]", masked)
    masked = _PHONE.sub("[số điện thoại]", masked)
    return _ID_NUMBER.sub("[số định danh]", masked)
