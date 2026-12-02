"""AI help for IT tickets (CN-09, CN-10).

classify: category + priority + confidence for a new ticket. Keyword rules
answer first (no tokens, deterministic); when they are unsure and an LLM is
configured, the LLM decides within a short budget. The employee sees the
result before sending and may change it.

suggest: handling steps for the IT staff, grounded in the knowledge base
through the question-answering agent. When the KB has nothing relevant, a
per-category checklist is returned without citations, marked as such.
"""
import logging
import re
import unicodedata
from typing import Callable, Dict, List, Optional, Tuple

from app.llm_client import chat_completion, parse_json_object, resolve_llm

logger = logging.getLogger(__name__)

CATEGORIES = ("NETWORK", "HARDWARE", "SOFTWARE", "ACCOUNT", "OTHER")
PRIORITIES = ("LOW", "MEDIUM", "HIGH", "URGENT")

# Accent-free keywords (text is folded before matching) and their weight.
CATEGORY_KEYWORDS: Dict[str, Dict[str, float]] = {
    "NETWORK": {
        "vpn": 3, "wifi": 3, "wi-fi": 3, "mang": 2, "internet": 3, "ket noi": 2,
        "lan": 2, "dns": 3, "proxy": 3, "router": 3, "switch": 2, "ping": 2,
        "bang thong": 3, "mat mang": 3, "cham mang": 3,
    },
    "HARDWARE": {
        "may in": 3, "man hinh": 3, "ban phim": 3, "chuot": 3, "laptop": 2,
        "may tinh": 2, "o cung": 3, "ram": 2, "sac": 2, "pin": 2, "loa": 2,
        "tai nghe": 2, "webcam": 3, "phan cung": 3, "khong len nguon": 3, "may chieu": 3,
    },
    "SOFTWARE": {
        "phan mem": 3, "cai dat": 2, "cap nhat": 2, "update": 2, "office": 3,
        "word": 2, "excel": 3, "outlook": 2, "onedrive": 3, "teams": 3, "zoom": 3,
        "ung dung": 2, "license": 3, "ban quyen": 3, "virus": 3, "crash": 3,
        "bi treo": 2, "loi phan mem": 3, "trinh duyet": 2,
    },
    "ACCOUNT": {
        "mat khau": 3, "tai khoan": 3, "dang nhap": 2, "bi khoa": 3, "khoa tai khoan": 3,
        "phan quyen": 3, "quyen truy cap": 3, "erp": 2, "email": 2, "otp": 3,
        "xac thuc": 2, "2fa": 3, "reset": 2, "cap quyen": 3,
    },
}

PRIORITY_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "URGENT": (
        "khan cap", "gap", "ngay lap tuc", "toan bo", "ca phong", "ca cong ty",
        "khong the lam viec", "sap", "ngung hoat dong", "mat du lieu", "virus", "tan cong",
    ),
    "HIGH": (
        "khong truy cap duoc", "khong dang nhap duoc", "khong ket noi duoc", "bi khoa",
        "khong hoat dong", "khong vao duoc", "loi", "hong", "mat ket noi", "hop",
    ),
    "LOW": ("de nghi", "xin cap", "huong dan", "hoi", "khi nao", "neu duoc", "khong gap", "tham khao"),
}

# Rules below this confidence ask the LLM, when one is configured.
LLM_CONFIDENCE_THRESHOLD = 0.6
CLASSIFY_BUDGET_S = 12.0

CHECKLISTS: Dict[str, List[str]] = {
    "NETWORK": [
        "Xác định phạm vi: chỉ máy người yêu cầu hay cả phòng/tầng bị mất kết nối.",
        "Kiểm tra cáp mạng, Wi-Fi và địa chỉ IP của máy (ipconfig); thử ping cổng mặc định và máy chủ DNS.",
        "Với VPN: kiểm tra tài khoản còn hiệu lực, đăng xuất phiên cũ, cập nhật phần mềm VPN rồi kết nối lại.",
        "Nếu nhiều người cùng lỗi, kiểm tra switch/router và báo nhóm hạ tầng.",
    ],
    "HARDWARE": [
        "Xác nhận thiết bị, mã tài sản và hiện tượng lỗi (không lên nguồn, kẹt giấy, sọc màn hình...).",
        "Kiểm tra nguồn điện, dây cáp và kết nối; khởi động lại thiết bị.",
        "Cập nhật hoặc cài lại driver nếu thiết bị không được nhận.",
        "Nếu là lỗi phần cứng, lập phiếu sửa chữa/bảo hành và cấp thiết bị thay thế tạm thời.",
    ],
    "SOFTWARE": [
        "Ghi lại tên phần mềm, phiên bản và thông báo lỗi (ảnh chụp màn hình nếu có).",
        "Khởi động lại ứng dụng/máy, cài bản cập nhật mới nhất.",
        "Kiểm tra bản quyền và quyền cài đặt; gỡ và cài lại nếu lỗi còn.",
        "Quét virus nếu phần mềm có dấu hiệu bất thường.",
    ],
    "ACCOUNT": [
        "Xác minh danh tính người yêu cầu trước khi thao tác trên tài khoản.",
        "Kiểm tra trạng thái tài khoản (bị khóa, hết hạn mật khẩu) trên hệ thống quản trị.",
        "Đặt lại mật khẩu tạm thời hoặc mở khóa, yêu cầu người dùng đổi mật khẩu ở lần đăng nhập tiếp theo.",
        "Với yêu cầu cấp quyền, xác nhận phê duyệt của quản lý trực tiếp trước khi cấp.",
    ],
    "OTHER": [
        "Liên hệ người yêu cầu để làm rõ hiện tượng và mức ảnh hưởng.",
        "Phân loại lại ticket vào đúng danh mục sau khi đã làm rõ.",
        "Xử lý hoặc chuyển cho bộ phận phụ trách, ghi chú kết quả vào ticket.",
    ],
}


def fold(text: str) -> str:
    """Lowercase without Vietnamese accents, so 'Mật khẩu' matches 'mat khau'."""
    text = unicodedata.normalize("NFD", (text or "").lower()).replace("đ", "d")
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def _contains(text: str, keyword: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(keyword)}(?![a-z0-9])", text) is not None


def classify_by_rules(title: str, description: str) -> Dict[str, object]:
    # The title says what is wrong most directly: it counts twice.
    text = fold(f"{title} {title} {description}")
    scores = {
        category: sum(weight for keyword, weight in keywords.items() if _contains(text, keyword))
        for category, keywords in CATEGORY_KEYWORDS.items()
    }
    total = sum(scores.values())
    if total == 0:
        category, confidence = "OTHER", 0.3
    else:
        category = max(scores, key=lambda key: scores[key])
        share = scores[category] / total          # how clearly one category wins
        strength = min(1.0, scores[category] / 6)  # how much evidence there is
        confidence = round(0.35 + 0.6 * share * strength, 2)

    priority = "MEDIUM"
    for level in ("URGENT", "HIGH", "LOW"):
        if any(_contains(text, keyword) for keyword in PRIORITY_KEYWORDS[level]):
            priority = level
            break
    return {"category": category, "priority": priority, "confidence": confidence, "source": "rules"}


CLASSIFY_PROMPT = (
    "Bạn phân loại yêu cầu hỗ trợ IT của nhân viên. Trả về đúng một đối tượng JSON:\n"
    '{"category": một trong NETWORK, HARDWARE, SOFTWARE, ACCOUNT, OTHER,'
    ' "priority": một trong LOW, MEDIUM, HIGH, URGENT, "confidence": số từ 0 đến 1}\n'
    "URGENT: nhiều người hoặc cả bộ phận không làm việc được, mất dữ liệu, sự cố bảo mật. "
    "HIGH: một người không làm việc được. MEDIUM: làm việc được nhưng bất tiện. LOW: đề nghị, hỏi hướng dẫn."
)


def classify(title: str, description: str, llm_factory: Callable = resolve_llm) -> Dict[str, object]:
    result = classify_by_rules(title, description)
    if result["confidence"] >= LLM_CONFIDENCE_THRESHOLD:
        return result
    llm = llm_factory()
    if llm is None:
        return result
    try:
        reply = chat_completion(
            llm,
            [
                {"role": "system", "content": CLASSIFY_PROMPT},
                {"role": "user", "content": f"Tiêu đề: {title}\nMô tả: {description}"},
            ],
            temperature=0.0,
            max_tokens=120,
            budget_s=CLASSIFY_BUDGET_S,
        )
    except Exception as exc:  # quota, timeout...: the rules' answer stands
        logger.info("Ticket classification kept the rules' answer: %s", exc)
        return result
    data = parse_json_object(reply) or {}
    category = str(data.get("category", "")).upper()
    priority = str(data.get("priority", "")).upper()
    if category not in CATEGORIES or priority not in PRIORITIES:
        return result
    try:
        confidence = max(0.0, min(1.0, float(data.get("confidence", 0.7))))
    except (TypeError, ValueError):
        confidence = 0.7
    return {"category": category, "priority": priority, "confidence": round(confidence, 2), "source": "llm"}


REFUSAL_MARKERS = ("chua tim thay", "khong tim thay", "khong co thong tin", "khong du thong tin")


def _steps_from_answer(answer: str) -> List[str]:
    lines = [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip() for line in (answer or "").splitlines()]
    steps = [line for line in lines if len(line) > 3]
    if len(steps) <= 1:
        text = " ".join(steps)
        steps = [part.strip() for part in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ỹ])", text) if len(part.strip()) > 3]
    return steps[:6]


def suggest(
    title: str,
    description: str,
    category: Optional[str],
    ask: Callable[[str], object],
) -> Dict[str, object]:
    """`ask(query)` returns an AskResponse-like object (answer, citations)."""
    query = f"Hướng dẫn xử lý sự cố IT: {title}. {description}".strip()
    try:
        response = ask(query)
        answer = getattr(response, "answer", "") or ""
        citations = list(getattr(response, "citations", []) or [])
    except Exception as exc:
        logger.warning("Ticket suggestion could not query the KB: %s", exc)
        answer, citations = "", []

    if citations and not any(marker in fold(answer) for marker in REFUSAL_MARKERS):
        steps = _steps_from_answer(answer)
        if steps:
            return {"steps": steps, "citations": citations, "source": "kb"}
    key = category if category in CHECKLISTS else classify_by_rules(title, description)["category"]
    return {"steps": list(CHECKLISTS[key]), "citations": [], "source": "checklist"}
