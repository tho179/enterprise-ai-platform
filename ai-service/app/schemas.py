from typing import List, Literal, Optional, Dict, Any
from pydantic import BaseModel, Field

from app.config import settings

# Governance codes (backend DocumentLabels, ADR 0003).
Domain = Literal["nhan_su", "quan_tri", "cong_nghe_thong_tin", "kinh_doanh_marketing",
                 "tai_chinh_ke_toan", "van_hanh", "phap_che", "chung"]
Authority = Literal["noi_bo_bat_buoc", "noi_bo_huong_dan", "tham_khao_ngoai"]

class ChunkMetadata(BaseModel):
    document_id: Optional[str] = None
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    section_path: List[str] = Field(default_factory=list)
    document_type: Optional[str] = None

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=settings.MAX_QUERY_CHARS, description="Natural language search query")
    top_k: int = Field(default=5, ge=1, le=50, description="Number of chunks to retrieve")
    document_id: Optional[str] = Field(default=None, description="Optional document ID to filter results")
    min_score: float = Field(default=0.3, ge=0.0, le=1.0, description="Minimum cosine similarity threshold")
    user_roles: Optional[List[str]] = Field(default=None, description="Set by the backend gateway; None means no role filter")
    domains: Optional[List[Domain]] = Field(default=None, description="Only documents of these domains; None = all")
    authorities: Optional[List[Authority]] = Field(default=None, description="Only documents of these authority levels; None = all")

class SearchResultItem(BaseModel):
    chunk_id: Optional[str] = None
    score: float
    content: str
    metadata: ChunkMetadata

class SearchResponse(BaseModel):
    success: bool = True
    query: str
    total: int
    execution_time_ms: float
    data: List[SearchResultItem]

class IngestChunkItem(BaseModel):
    chunk_id: str
    chunk_index: Optional[int] = None
    content: str
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)

class IngestBatchRequest(BaseModel):
    chunks: List[IngestChunkItem] = Field(..., min_length=1, description="List of chunks to ingest")

class IngestResponse(BaseModel):
    success: bool = True
    upserted_count: int
    collection_name: str
    total_points_in_db: int
    graph_synced_count: int = 0

class DeleteVectorsResponse(BaseModel):
    success: bool = True
    deleted_count: int
    total_points_in_db: int
    graph_deleted_count: int = 0

class ChatMessage(BaseModel):
    # Only these two: a client-supplied "system" turn would reach the LLM as an
    # instruction (OWASP LLM01).
    role: Literal["user", "assistant"] = Field(..., description="Role of the speaker: 'user' or 'assistant'")
    # A hard cap against abuse only: earlier answers can be long, so the
    # prompt gets them cut to MAX_HISTORY_CHARS (guardrails.trim_history).
    content: str = Field(..., max_length=20000, description="Message text content")

class CitationItem(BaseModel):
    index: int
    chunk_id: str
    score: float
    document_id: Optional[str] = None
    section_path: List[str] = Field(default_factory=list)
    pages: str
    snippet: str
    # Where the passage comes from, so the UI can open it: an uploaded PDF
    # (source_type "upload", opened through the backend), a KB1 PDF file or a
    # KB2 web page (source_uri). See SourceType in 00_ontology.cypher.
    title: Optional[str] = None
    source_type: Optional[str] = None
    source_uri: Optional[str] = None
    # Governance labels (ADR 0003): the UI badge (internal rule / guidance /
    # external reference) and the LLM policy (sensitivity).
    authority: Optional[str] = None
    domain: Optional[str] = None
    sensitivity: Optional[str] = None
    # The document version the passage was read from, so the chat history can
    # reopen exactly that version later (ADR 0005).
    version_id: Optional[str] = None
    # pdf, docx, xlsx, md, html, txt (ADR 0006). Only PDF has a highlighted view.
    file_format: Optional[str] = None
    # Set when a later amendment changed part of this article (KB rule AM1).
    amended_note: Optional[str] = None
    # A law on the same topic, offered as further reading under an answer that
    # rests on the company's own rules. Not evidence for the answer.
    further_reading: bool = False

class AskRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=settings.MAX_QUERY_CHARS, description="Natural language question")
    top_k: int = Field(default=3, ge=1, le=10, description="Number of context chunks to retrieve")
    document_id: Optional[str] = Field(default=None, description="Filter question context to a specific document ID")
    min_score: float = Field(default=0.35, ge=0.0, le=1.0, description="Minimum similarity threshold")
    history: Optional[List[ChatMessage]] = Field(
        default_factory=list,
        max_length=settings.MAX_HISTORY_MESSAGES,
        description="Previous conversation messages for multi-turn chat",
    )
    user_roles: Optional[List[str]] = Field(default=None, description="Set by the backend gateway; None means no role filter")
    # The chat's scope selector (ADR 0003); None = all documents.
    domains: Optional[List[Domain]] = Field(default=None, description="Only documents of these domains")
    authorities: Optional[List[Authority]] = Field(default=None, description="Only documents of these authority levels")
    # The chat tab (ADR 0009). The backend sets domains/authorities from it;
    # here it only selects the answer style (app/chat_scopes.py).
    scope: Optional[Literal["chung"]] = None

class AskResponse(BaseModel):
    success: bool = True
    query: str
    answer: str
    citations: List[CitationItem]
    execution_time_ms: float
    model_used: str
    graph_candidates: int = 0
    verified: Optional[bool] = None
    timings_ms: Dict[str, float] = Field(default_factory=dict)
    # Chỉ dùng cho benchmark: top-k trước bước lọc câu trả lời.
    retrieved_chunk_ids: List[str] = Field(default_factory=list)
    retrieved_contents: List[str] = Field(default_factory=list)
    # Các bước của tác tử: nhận thức, luật được kích hoạt, công cụ, kết quả.
    agent_trace: List[Dict[str, Any]] = Field(default_factory=list)
    # Prompt-injection patterns seen in the question/history ("ignore_instructions")
    # or in a cited passage ("context:ignore_instructions"); see app/guardrails.py.
    guardrail_flags: List[str] = Field(default_factory=list)
    # Domain the question most likely belongs to (app/domain_router.py), for the
    # UI to offer narrowing the scope; never applied silently.
    detected_domain: Optional[str] = None
    # Tokens of every LLM call made for this answer (generation + verification).
    llm_usage: Dict[str, int] = Field(default_factory=dict)
    # False while the amendment rules have yet to run over an upload: the answer
    # may quote an article the new document replaces, so it must not be kept.
    cacheable: bool = True

class ExtractedWord(BaseModel):
    """Một từ với tọa độ khung hình theo tỷ lệ 0..1 (x, y là góc trên-trái)."""
    text: str
    x: float
    y: float
    w: float
    h: float

class ExtractedPage(BaseModel):
    page: int
    text: str
    source: str
    words: List[ExtractedWord] = Field(default_factory=list)

class ExtractedChunk(BaseModel):
    index: int
    pageStart: int
    pageEnd: int
    headingLevel: int = 0
    sectionPath: List[str] = Field(default_factory=list)
    content: str

class CompareChunk(BaseModel):
    content: str
    sectionPath: List[str] = Field(default_factory=list)

class CompareDocument(BaseModel):
    """A document as document-service holds it, not yet in the knowledge base."""
    documentId: str
    title: str
    allowedRoles: List[str] = Field(default_factory=lambda: ["*"])
    chunks: List[CompareChunk] = Field(..., min_length=1)

class CompareRequest(CompareDocument):
    # Other versions waiting for a reviewer: the same file may be sent twice.
    pending: List[CompareDocument] = Field(default_factory=list)
    # True for the next version of a document that already answers questions.
    nextVersion: bool = False
    # Show the changes against this document instead of the suggested one.
    targetId: Optional[str] = None

class ExtractResponse(BaseModel):
    success: bool = True
    pageCount: int
    nativePages: int
    ocrPages: int
    pages: List[ExtractedPage]
    chunks: List[ExtractedChunk] = Field(default_factory=list)
