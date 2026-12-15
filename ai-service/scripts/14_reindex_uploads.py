"""Re-chunk and re-embed every uploaded document through the backend pipeline.

Use after changing the reader, the chunker or the embedding model. Runs from the
host with an administrator's account; the password is asked for when left out:
    python ai-service/scripts/14_reindex_uploads.py --email admin@congty.vn
    python ai-service/scripts/14_reindex_uploads.py --email admin@congty.vn --codes CS-ANTT QT-DGNCC
"""
from __future__ import annotations

import argparse
import getpass
import json
import sys
import time
import urllib.error
import urllib.request


def call(base: str, method: str, path: str, token: str = "", body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(base + path, data=data, method=method)
    request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


class Session:
    """Signed in, and again when the token expires: scans take longer than it lasts."""

    def __init__(self, base: str, email: str, password: str):
        self.base, self.account = base, {"email": email, "password": password}
        self._sign_in()

    def _sign_in(self) -> None:
        login = call(self.base, "POST", "/api/auth/login", body=self.account)
        self.token = login.get("token") or login.get("accessToken")

    def call(self, method: str, path: str) -> dict:
        try:
            return call(self.base, method, path, self.token)
        except urllib.error.HTTPError as exc:
            if exc.code != 401:
                raise
            self._sign_in()
            return call(self.base, method, path, self.token)


def wait(session: Session, task_id: str, timeout_s: int) -> dict:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        status = session.call("GET", f"/api/ai/status/{task_id}")
        if status["status"] != "PROCESSING":
            return status
        time.sleep(3)
    return {"status": "TIMEOUT", "chunkCount": 0, "message": "still processing"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:8080")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", help="asked for when left out")
    parser.add_argument("--codes", nargs="+", metavar="CODE", help="only these document codes")
    parser.add_argument("--timeout", type=int, default=1800, help="seconds per document")
    args = parser.parse_args()

    password = args.password or getpass.getpass("Mật khẩu: ")
    session = Session(args.base, args.email, password)
    documents = session.call("GET", "/api/documents")["items"]
    if args.codes:
        unknown = set(args.codes) - {document["documentCode"] for document in documents}
        if unknown:
            parser.error(f"no such document: {', '.join(sorted(unknown))}")
        documents = [document for document in documents if document["documentCode"] in args.codes]

    failed = 0
    for document in documents:
        version = document["currentVersion"]
        if version["status"] != "INGESTED":
            print(f"SKIP {document['documentCode']}: status {version['status']}", flush=True)
            continue
        started = time.time()
        try:
            ticket = session.call("POST", f"/api/documents/versions/{version['id']}/reindex")
        except urllib.error.HTTPError as exc:
            failed += 1
            print(f"FAIL {document['documentCode']}: HTTP {exc.code} {exc.read()[:200]!r}", flush=True)
            continue
        result = wait(session, ticket["taskId"], args.timeout)
        ok = result["status"] == "INGESTED"
        failed += 0 if ok else 1
        print(
            f"{'OK  ' if ok else 'FAIL'} {document['documentCode']}: "
            f"{version.get('chunkCount')} -> {result.get('chunkCount')} chunks "
            f"in {time.time() - started:.0f}s {'' if ok else result.get('message')}",
            flush=True,
        )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
