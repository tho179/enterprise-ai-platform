"""Which domain a question most likely belongs to (ADR 0003).

A suggestion for the chat UI ("Đang hỏi về IT - thu hẹp phạm vi?"), never a
filter applied behind the user's back: a wrong guess would hide the answer.
Keyword lists match accent-folded words; the domain with the most matches wins
and a tie means no suggestion.
"""
from __future__ import annotations

import re
from typing import Dict, Optional, Tuple

from app.embedding_service import fold_text

KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "cong_nghe_thong_tin": (
        "mat khau", "password", "email", "vpn", "may tinh", "laptop", "phan mem", "wifi",
        "tai khoan", "dang nhap", "an ninh thong tin", "an toan thong tin", "ma doc", "virus",
        "ransomware", "sao luu", "backup", "mang noi bo", "he thong cntt", "lua dao", "phishing",
        "chu ky so", "xac thuc", "helpdesk", "it support",
    ),
    "nhan_su": (
        "nghi phep", "nghi viec", "luong", "thuong", "bao hiem", "hop dong lao dong", "ky luat",
        "tuyen dung", "thu viec", "thai san", "ket hon", "di muon", "di tre", "nguoi lao dong",
        "phuc loi", "cham cong", "lam them gio", "nghi om", "nhan su",
    ),
    "quan_tri": (
        "co dong", "hoi dong quan tri", "dai hoi dong", "dieu le", "von dieu le", "co phan",
        "co tuc", "tong giam doc", "uy ban kiem toan", "nghi quyet", "bieu quyet",
    ),
    "kinh_doanh_marketing": (
        "ban hang", "khach hang", "marketing", "quang cao", "thuong mai dien tu", "san pham",
        "thuong hieu", "khuyen mai", "livestream", "mang xa hoi", "san tmdt", "tiep thi",
    ),
    "tai_chinh_ke_toan": (
        "ke toan", "bao cao tai chinh", "doanh thu", "loi nhuan", "thue", "hoa don", "ngan sach",
        "chi phi", "thanh toan",
    ),
    "van_hanh": (
        "nha cung cap", "mua hang", "kho", "giao hang", "chat luong", "an ninh bao ve", "vu viec",
    ),
    "phap_che": (
        "phap luat", "nghi dinh", "tranh chap", "khieu nai", "toa an", "vi pham phap luat",
    ),
}
_PATTERNS = {
    domain: [re.compile(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])") for word in words]
    for domain, words in KEYWORDS.items()
}


def detect_domain(question: str) -> Optional[str]:
    folded = fold_text(question or "")
    scores = {domain: sum(bool(p.search(folded)) for p in patterns) for domain, patterns in _PATTERNS.items()}
    best = max(scores.values(), default=0)
    if best == 0:
        return None
    winners = [domain for domain, score in scores.items() if score == best]
    return winners[0] if len(winners) == 1 else None
