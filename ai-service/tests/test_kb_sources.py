"""The original PDF behind a KB1 citation (app/api/v1/kb_sources.py)."""
import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.api.v1 import kb_sources
from app.config import settings
from app.main import app

client = TestClient(app)


class FakeStore:
    def __init__(self, row):
        self.row, self.calls = row, []

    def kb_source_chunk(self, chunk_id, roles):
        self.calls.append((chunk_id, roles))
        return self.row


@pytest.fixture
def kb(tmp_path, monkeypatch):
    """A three-page PDF with a text layer under data/documents, and a store pointing at it."""
    monkeypatch.setattr(settings, "INTERNAL_API_TOKEN", "")
    monkeypatch.chdir(tmp_path)
    folder = tmp_path / "data" / "documents" / "dieu_le"
    folder.mkdir(parents=True)
    pdf = pymupdf.open()
    for text in ("Trang mot gioi thieu chung ve cong ty", "Von dieu le cua cong ty la muoi ty dong",
                 "Trang ba noi ve co dong va co phan"):
        pdf.new_page().insert_text((72, 72), text)
    pdf.save(folder / "Dieu_le.pdf")

    def use(row):
        store = FakeStore(row)
        monkeypatch.setattr(kb_sources, "get_store", lambda: store)
        return store
    return use


ROW = {"chunk_id": "chk-1", "content": "Von dieu le cua cong ty la muoi ty dong", "page_start": 2,
       "page_end": 2, "title": "Dieu le", "source_uri": "data/documents/dieu_le/Dieu_le.pdf"}


def test_returns_the_passage_and_only_the_words_of_its_pages(kb):
    store = kb(ROW)
    response = client.get("/api/v1/kb-sources/chk-1", params={"roles": ["EMPLOYEE"]})
    assert response.status_code == 200
    body = response.json()
    assert (body["pageStart"], body["pageEnd"], body["fileName"]) == (2, 2, "Dieu_le.pdf")
    assert [page["page"] for page in body["pages"]] == [2]
    assert "dieu" in [word["text"] for word in body["pages"][0]["words"]]
    assert store.calls == [("chk-1", ["EMPLOYEE"])]


def test_an_administrator_is_not_filtered_by_role(kb):
    store = kb(ROW)
    assert client.get("/api/v1/kb-sources/chk-1").status_code == 200
    assert store.calls == [("chk-1", None)]


def test_serves_the_original_pdf(kb):
    kb(ROW)
    response = client.get("/api/v1/kb-sources/chk-1/file")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_a_passage_the_role_may_not_read_is_not_found(kb):
    kb(None)
    assert client.get("/api/v1/kb-sources/chk-1", params={"roles": ["EMPLOYEE"]}).status_code == 404
    assert client.get("/api/v1/kb-sources/chk-1/file").status_code == 404


@pytest.mark.parametrize("uri", ["data/documents/../../secret.pdf", "data/uploads/x.pdf",
                                 "data/documents/dieu_le/missing.pdf"])
def test_never_serves_a_file_outside_the_kb_documents(kb, tmp_path, uri):
    (tmp_path / "secret.pdf").write_bytes(b"%PDF-1.4 secret")
    kb({**ROW, "source_uri": uri})
    assert client.get("/api/v1/kb-sources/chk-1/file").status_code == 404


def test_a_knowledge_graph_that_is_down_is_reported(monkeypatch):
    monkeypatch.setattr(settings, "INTERNAL_API_TOKEN", "")

    def down():
        raise RuntimeError("neo4j down")
    monkeypatch.setattr(kb_sources, "get_store", down)
    assert client.get("/api/v1/kb-sources/chk-1").status_code == 503
