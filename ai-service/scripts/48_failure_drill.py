"""Stop one container at a time on a COPY of the platform and see which functions still answer.

    python ai-service/scripts/48_failure_drill.py --base http://localhost:3100 --project eakwptest --password ... --out FILE.json

For each container: stop it, try every function once, start it again, wait until it is healthy
and measure how long that took. The real stack (port 3000) is refused.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import time
from datetime import date, timedelta
from pathlib import Path

spec = importlib.util.spec_from_file_location("cases", Path(__file__).with_name("43_functional_cases.py"))
cases = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cases)

QUESTIONS = ["Nhiệm kỳ của thành viên Hội đồng Quản trị là bao lâu?", "Thời giờ làm việc bình thường của người lao động?",
             "Công ty có được sử dụng lao động trẻ em không?", "Thông báo mời họp Đại hội đồng cổ đông gửi trước bao nhiêu ngày?",
             "Ủy ban Kiểm toán có bao nhiêu thành viên?", "Quy chế quản trị rủi ro áp dụng cho ai?",
             "Hội đồng Quản trị phải họp ít nhất bao nhiêu lần?", "Cổ tức phải được thanh toán trong thời hạn bao lâu?",
             "Công ty có thể mua lại cổ phần của chính mình không?", "Người đại diện theo pháp luật của công ty là ai?",
             "Chính sách nhân quyền cam kết những gì?", "Quyền của Đại hội đồng cổ đông gồm những gì?",
             "Chủ tịch Hội đồng Quản trị có được kiêm Tổng Giám đốc không?"]
TARGETS = ["redis", "rabbitmq", "qdrant", "neo4j", "ai-service", "assistant-service", "document-service",
           "workplace-service", "work-service", "identity-service", "postgres"]


def docker(*args):
    return subprocess.run(["docker", *args], capture_output=True, text=True, check=False).stdout.strip()


def probe(api, question, day, who_asks):
    """One try of each function: (code, seconds, what the user reads)."""
    steps = {
        "dang_nhap": (None, "POST", "/api/auth/login", {"email": "lhb@congty.vn", "password": cases.S["password"]}),
        "tai_lieu": ("nva", "GET", "/api/documents", None),
        "hoi_dap": ("nva", "POST", "/api/ai/chat", {"query": question}),
        "nghi_phep": (who_asks, "POST", "/api/leave-requests", {"startDate": str(day), "endDate": str(day), "reason": "Thử sự cố"}),
        "yeu_cau_it": ("nva", "POST", "/api/it-requests", {"title": "Máy in kẹt giấy", "description": "Máy in tầng 3 kẹt giấy.",
                                                            "category": "HARDWARE", "priority": "MEDIUM"}),
        "cong_viec": ("nva", "GET", "/api/work/tasks/counts", None),
    }
    out = {}
    for name, (who, method, path, body) in steps.items():
        started = time.time()
        try:
            code, answer = api.call(who, method, path, body)
        except Exception as e:                                                                # noqa: BLE001
            code, answer = 0, {"message": f"{type(e).__name__}: {e}"}
        text = cases.said(code, answer)
        if name == "hoi_dap" and code == 200:
            text += f" | trích dẫn {len(answer.get('citations') or [])} | {answer.get('model_used') or answer.get('modelUsed')} | {str(answer.get('answer'))[:120]}"
        out[name] = {"code": code, "seconds": round(time.time() - started, 1), "text": text}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--project", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.base.rstrip("/").endswith(":3000") or args.project == "enterprise-ai-platform":
        raise SystemExit("That is the real stack; run the drill on a copy.")
    cases.S["password"] = args.password
    api = cases.Api(args.base.rstrip("/"))
    staff = ("nva", "lhb", "vtc")                                                          # in turn: each has few days left
    for who in staff:
        cases.login(api, who)
    day = date.today() + timedelta(days=60)
    rows = []
    for i, target in enumerate([None, *TARGETS]):
        day += timedelta(days=7 - day.weekday() if day.weekday() > 3 else 1)          # a free working day each time
        name = f"{args.project}-{target}-1"
        if target:
            docker("stop", name)
        row = {"stopped": target or "(không)", **probe(api, QUESTIONS[i % len(QUESTIONS)], day, staff[i % 3])}
        if target:
            started = time.time()
            docker("start", name)
            while docker("inspect", "-f", "{{.State.Health.Status}}", name) != "healthy" and time.time() - started < 240:
                time.sleep(1)
            row["healthy_again_s"] = round(time.time() - started)
            time.sleep(12)                                                                   # let the breakers close
        rows.append(row)
        print(row["stopped"], row.get("healthy_again_s"), {k: (v["code"], v["seconds"], v["text"][:150]) for k, v in row.items() if isinstance(v, dict)}, flush=True)
        args.out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
