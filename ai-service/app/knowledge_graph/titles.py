"""Readable names for the KB1 PDFs.

A KB1 document is titled by its ASCII file name (``Noi_quy_lao_dong.pdf`` gives
"Noi quy lao dong") and its id is derived from that title, so the stored title
stays as it is. Citations and answers show the accented name instead; amendments
that share a number ("lần 1") are told apart by the year they took effect.
"""
from __future__ import annotations

from typing import Optional

DISPLAY_TITLES = {
    "Chinh sach an ninh thong tin": "Chính sách an ninh thông tin",
    "Chinh sach nhan quyen": "Chính sách nhân quyền",
    "Dieu le cong ty 2021": "Điều lệ công ty 2021",
    "Dieu le cong ty 2025": "Điều lệ công ty 2025",
    "Dieu le cong ty 2026": "Điều lệ công ty 2026",
    "Noi quy lao dong": "Nội quy lao động",
    "Phu luc sua doi dieu le lan 1": "Phụ lục sửa đổi điều lệ lần 1 (2022)",
    "Phu luc sua doi dieu le lan 1 1": "Phụ lục sửa đổi điều lệ lần 1 (2016)",
    "Phu luc sua doi dieu le lan 1 2": "Phụ lục sửa đổi điều lệ lần 1 (2012)",
    "Phu luc sua doi dieu le lan 10": "Phụ lục sửa đổi điều lệ lần 10 (2020)",
    "Phu luc sua doi dieu le lan 2": "Phụ lục sửa đổi điều lệ lần 2 (2022)",
    "Phu luc sua doi dieu le lan 2 1": "Phụ lục sửa đổi điều lệ lần 2 (2017)",
    "Phu luc sua doi dieu le lan 2 2": "Phụ lục sửa đổi điều lệ lần 2 (2013)",
    "Phu luc sua doi dieu le lan 3": "Phụ lục sửa đổi điều lệ lần 3 (2021)",
    "Phu luc sua doi dieu le lan 3 1": "Phụ lục sửa đổi điều lệ lần 3 (2013)",
    "Phu luc sua doi dieu le lan 3 2": "Phụ lục sửa đổi điều lệ lần 3 (2017)",
    "Phu luc sua doi dieu le lan 4": "Phụ lục sửa đổi điều lệ lần 4 (2013)",
    "Phu luc sua doi dieu le lan 4 1": "Phụ lục sửa đổi điều lệ lần 4 (2018)",
    "Phu luc sua doi dieu le lan 5": "Phụ lục sửa đổi điều lệ lần 5 (2014)",
    "Phu luc sua doi dieu le lan 5 1": "Phụ lục sửa đổi điều lệ lần 5 (2024)",
    "Phu luc sua doi dieu le lan 6": "Phụ lục sửa đổi điều lệ lần 6 (2014)",
    "Phu luc sua doi dieu le lan 7": "Phụ lục sửa đổi điều lệ lần 7 (2015)",
    "Phu luc sua doi dieu le lan 7 1": "Phụ lục sửa đổi điều lệ lần 7 (2019)",
    "Phu luc sua doi dieu le lan 8": "Phụ lục sửa đổi điều lệ lần 8 (2015)",
    "Phu luc sua doi dieu le lan 8 1": "Phụ lục sửa đổi điều lệ lần 8 (2019)",
    "Phu luc sua doi dieu le lan 9": "Phụ lục sửa đổi điều lệ lần 9 (2019)",
    "Phu luc sua doi dieu le lan khac": "Phụ lục sửa đổi điều lệ lần khác (2020)",
    "Phu luc sua doi dieu le lan khac 1": "Phụ lục sửa đổi điều lệ lần khác (2013)",
    "Quy che hoat dong HDQT": "Quy chế hoạt động HĐQT",
    "Quy che quan tri cong ty": "Quy chế quản trị công ty",
    "Quy che quan tri rui ro": "Quy chế quản trị rủi ro",
    "Quy trinh danh gia nha cung cap": "Quy trình đánh giá nhà cung cấp",
    "Quy trinh giai quyet khieu nai": "Quy trình giải quyết khiếu nại",
    "Quy trinh xu ly vu viec": "Quy trình xử lý vụ việc",
    "Thoa uoc lao dong tap the": "Thỏa ước lao động tập thể",
}


def display_title(title: Optional[str]) -> Optional[str]:
    """The name people read for a stored document title."""
    if not title:
        return title
    return DISPLAY_TITLES.get(title.strip(), title)
