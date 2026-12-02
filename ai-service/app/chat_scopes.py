"""Answer style per chat scope (ADR 0009).

Which documents a scope covers is decided by the backend (`ChatScope.java`),
which sends the matching `domains` / `authorities` filters with the scope key.
Here the key only adds how to write the answer for that kind of question.
"""
from __future__ import annotations

from typing import Dict, Literal, Optional

Scope = Literal["chung", "quy_che", "nhan_su", "it", "marketing", "tham_khao"]

STYLES: Dict[str, str] = {
    "quy_che": (
        "Phạm vi: QUY CHẾ – QUY ĐỊNH. Nêu rõ Điều/Khoản/mục trong tài liệu khi có. "
        "Nếu tài liệu không quy định điều được hỏi, nói rõ là không có quy định, không suy luận."
    ),
    "nhan_su": (
        "Phạm vi: NHÂN SỰ. Nêu rõ điều kiện, số ngày, mức hưởng đúng như tài liệu và ai áp dụng."
    ),
    "it": (
        "Phạm vi: CÔNG NGHỆ THÔNG TIN. Nếu câu hỏi hỏi cách làm, trình bày thành các bước "
        "đánh số theo đúng thứ tự trong tài liệu; giữ nguyên tên phần mềm, menu, lệnh."
    ),
    "marketing": (
        "Phạm vi: KINH DOANH – MARKETING. Có thể tổng hợp nhiều đoạn, mỗi ý vẫn ghi nguồn."
    ),
    "tham_khao": (
        "Phạm vi: THAM KHẢO BÊN NGOÀI. Mở đầu câu trả lời bằng: "
        "\"Theo tài liệu tham khảo bên ngoài (không phải quy định của công ty):\"."
    ),
}


def style(scope: Optional[str]) -> str:
    return STYLES.get(scope or "", "")
