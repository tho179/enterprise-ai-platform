import os

from dotenv import load_dotenv

from app._extra_ca import install as _install_extra_ca

load_dotenv()
# Before any HTTPS client is created (Hugging Face, LLM): trust the extra root
# CA mounted at /certs when the host inspects TLS (certs/README.md).
_install_extra_ca()

def _secret(name: str, default: str = "") -> str:
    """A secret from a file when one is provided, else from the environment.

    Docker secrets (docker-compose.secrets.yml) mount /run/secrets/<NAME>;
    <NAME>_FILE may point elsewhere. Files keep keys out of `docker inspect`
    and of the process environment; .env-only setups keep working unchanged.
    """
    path = os.getenv(f"{name}_FILE") or f"/run/secrets/{name}"
    try:
        with open(path, encoding="utf-8") as handle:
            value = handle.read().strip()
        if value:
            return value
    except OSError:
        pass
    return os.getenv(name, default)


# Hugging Face commits of the default models, as cached on 2026-11-27.
PINNED_MODEL_REVISIONS = {
    "intfloat/multilingual-e5-small": "614241f622f53c4eeff9890bdc4f31cfecc418b3",
    "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1": "1427fd652930e4ba29e8149678df786c240d8825",
}


class Settings:

    APP_NAME: str = os.getenv(
        "APP_NAME",
        "Enterprise AI Service"
    )

    APP_HOST: str = os.getenv(
        "APP_HOST",
        "0.0.0.0"
    )

    APP_PORT: int = int(
        os.getenv("APP_PORT", "8001")
    )

    QDRANT_URL: str = os.getenv(
        "QDRANT_URL",
        "http://localhost:6333"
    )

    QDRANT_COLLECTION: str = os.getenv(
        "QDRANT_COLLECTION",
        "enterprise_documents"
    )
    QDRANT_API_KEY: str = _secret("QDRANT_API_KEY", "")
    # Local-disk fallback is for scripts and tests; a deployment must fail loudly.
    QDRANT_ALLOW_LOCAL_FALLBACK: bool = os.getenv("QDRANT_ALLOW_LOCAL_FALLBACK", "true").lower() in ("1", "true", "yes")

    EMBEDDING_MODEL: str = os.getenv(
        "EMBEDDING_MODEL",
        "intfloat/multilingual-e5-small"
    )
    # Pinned Hugging Face revisions (OWASP LLM03 supply chain): the vectors in
    # Qdrant/Neo4j and the gates were measured with these exact weights. A model
    # named by the environment gets its own revision or the latest.
    EMBEDDING_MODEL_REVISION: str = os.getenv(
        "EMBEDDING_MODEL_REVISION", PINNED_MODEL_REVISIONS.get(EMBEDDING_MODEL, "")
    )
    # E5 cần prefix khác nhau cho câu hỏi và đoạn văn; để trống nếu dùng
    # model khác không yêu cầu prefix.
    EMBEDDING_QUERY_PREFIX: str = os.getenv("EMBEDDING_QUERY_PREFIX", "query: ")
    EMBEDDING_PASSAGE_PREFIX: str = os.getenv("EMBEDDING_PASSAGE_PREFIX", "passage: ")
    EMBEDDING_FOLD_TEXT: bool = os.getenv("EMBEDDING_FOLD_TEXT", "false").lower() in ("1", "true", "yes")
    # Contextual passages: a chunk is embedded as "<document> › <section path>
    # <text>", so "3. Mật khẩu/ Passwords" is in the vector of a rule that only
    # says "bí mật chứng thực". Qdrant and Neo4j must be embedded the same way:
    # after changing it, run scripts/31_reembed.py.
    EMBED_SECTION_CONTEXT: bool = os.getenv("EMBED_SECTION_CONTEXT", "false").lower() in ("1", "true", "yes")

    QDRANT_STORAGE_PATH: str = os.getenv(
        "QDRANT_STORAGE_PATH",
        "data/qdrant_storage"
    )

    # Cross-encoder chấm lại độ liên quan của các ứng viên đầu: quyết định
    # "trả lời hay từ chối" đáng tin hơn hẳn cosine của model nhúng nhỏ.
    RERANKER_MODEL: str = os.getenv(
        "RERANKER_MODEL",
        "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
    )
    RERANKER_MODEL_REVISION: str = os.getenv(
        "RERANKER_MODEL_REVISION", PINNED_MODEL_REVISIONS.get(RERANKER_MODEL, "")
    )
    RERANK_CANDIDATES: int = int(os.getenv("RERANK_CANDIDATES", "10"))
    # Seconds after the last ingest batch before the amendment rules (AM1, AM2)
    # re-run over the corpus (app/knowledge_graph/service.schedule_amendments).
    AMENDMENT_SYNC_DELAY: float = float(os.getenv("AMENDMENT_SYNC_DELAY", "5"))
    # Internal-first needs internal passages among the candidates even when laws
    # and standards on the same topic outnumber them (app/rag_service.py):
    # an extra vector search among internal documents, and up to this many
    # internal hits added to the cross-encoder pool when external ones fill it.
    INTERNAL_CANDIDATES: int = int(os.getenv("INTERNAL_CANDIDATES", "60"))
    INTERNAL_RESERVE: int = int(os.getenv("INTERNAL_RESERVE", "5"))
    # The graph's best hits always reach the cross-encoder (app/rag_service.py).
    # 3 left out the password clauses the graph ranked 4th after a re-index; each
    # extra hit costs one cross-encoder pass.
    GRAPH_RESERVE: int = int(os.getenv("GRAPH_RESERVE", "5"))
    # Strongest answer windows in which an internal one, clearing its gate,
    # makes external references stop counting as evidence (app/answer_policy.py).
    INTERNAL_FIRST_WINDOWS: int = int(os.getenv("INTERNAL_FIRST_WINDOWS", "8"))
    # Company documents cited for one answer: a rule that the charter, the
    # governance code and the Board's regulation all state is shown from each,
    # not only from the best-scored one. 1 = the best-scored document only.
    ANSWER_SOURCES: int = int(os.getenv("ANSWER_SOURCES", "3"))
    RERANK_PASSAGE_CHARS: int = int(os.getenv("RERANK_PASSAGE_CHARS", "800"))
    # The cross-encoder also reads "<document> › <section path>" before the text: a
    # chunk cut from the middle of a long section ("không truyền Mật khẩu qua
    # email") says nothing about its subject without it (scores -5 without, -0.5 with).
    # Tesseract languages. "vie+eng" reads the English beside the Vietnamese cleanly
    # ("Internal Use Only") but drops the accents of Vietnamese capitals: on a policy
    # scan the all-caps words with accents fell from 186 to 104 and headings such
    # as "QUẢN LÝ TRUY CẬP" came out "QUAN LY TRUY CẬP", which costs retrieval more.
    # Left at "vie"; set OCR_LANG=vie+eng for a document that is mostly English.
    OCR_LANG: str = os.getenv("OCR_LANG", "vie")
    RERANK_SECTION_CONTEXT: bool = os.getenv("RERANK_SECTION_CONTEXT", "true").lower() in ("1", "true", "yes")
    # Dưới ngưỡng này thì từ chối, áp dụng cho mọi dạng câu hỏi. Giá trị đặt từ
    # bộ câu hỏi dò ban đầu, không dò lại trên bộ đánh giá trong data/eval.
    RERANK_GATE: float = float(os.getenv("RERANK_GATE", "-1.5"))
    # Gate for a passage that contains the exact date asked ("vào 8/2003"): the
    # exact match is the evidence, and the cross-encoder scores date-event pairs
    # low (-2.4 for the right timeline entry).
    ANCHOR_GATE: float = float(os.getenv("ANCHOR_GATE", "-4.0"))
    # Gate for an answer resting on external references only (authority
    # tham_khao_ngoai, no structural evidence): a wrong external answer reads
    # like company policy, so it needs stronger evidence than an internal one.
    # PROVISIONAL: unlike RERANK_GATE it was read off data/eval (correct
    # external answers >= -0.36, "bảo hành xe máy điện" -1.39); re-check it on
    # reviewed user questions (ADR 0008).
    EXTERNAL_GATE: float = float(os.getenv("EXTERNAL_GATE", "-1.0"))
    # With an LLM: when RERANK_GATE refuses, evidence down to this score goes to
    # the LLM, and the answer stands only if the verifier confirms it. The
    # cross-encoder scores paraphrases low ("đi muộn"/"đi trễ": -3.8).
    # Set equal to RERANK_GATE to switch off.
    LLM_RESCUE_GATE: float = float(os.getenv("LLM_RESCUE_GATE", "-5.0"))

    OPENAI_API_KEY: str = _secret("OPENAI_API_KEY", "")

    OPENAI_MODEL: str = os.getenv(
        "OPENAI_MODEL",
        "gpt-4o-mini"
    )

    GEMINI_API_KEY: str = _secret("GEMINI_API_KEY", "")

    GEMINI_MODEL: str = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.5-flash"
    )

    # Gemini 3 thinks by default and the thinking counts against max_tokens.
    GEMINI_REASONING_EFFORT: str = os.getenv("GEMINI_REASONING_EFFORT", "none")
    # Minimum gap between LLM calls, for keys with a low requests-per-minute quota.
    LLM_MIN_INTERVAL_S: float = float(os.getenv("LLM_MIN_INTERVAL_S", "0"))

    # Any OpenAI-compatible endpoint (Ollama, vLLM...); wins over the keys above.
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "")
    LLM_API_KEY: str = _secret("LLM_API_KEY", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "")
    LLM_TIMEOUT_S: float = float(os.getenv("LLM_TIMEOUT_S", "90"))
    LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "500"))
    # The chat answer only: an answer listing conditions, a formula and dates
    # ("thưởng tết") ran past 500 tokens and was cut mid-sentence. A short answer
    # still stops when it is done.
    LLM_ANSWER_MAX_TOKENS: int = int(os.getenv("LLM_ANSWER_MAX_TOKENS", "1200"))
    # Fallback chain, tried in order: "provider:model" separated by commas, e.g.
    #   gemini:gemini-3.5-flash,gemini:gemini-3.5-flash-lite@minimal,deepseek:deepseek-chat
    # ("@minimal" sets Gemini's reasoning effort for that entry only.)
    # Providers: gemini, openai, deepseek, groq, openrouter, local (LLM_BASE_URL),
    # anthropic. An entry whose key is missing is skipped. A model that answers
    # 429 / 5xx / times out rests for LLM_COOLDOWN_S and the next one is tried.
    # Empty: the single model chosen by the precedence in llm_client.resolve_llm.
    LLM_CHAIN: str = os.getenv("LLM_CHAIN", "")
    LLM_COOLDOWN_S: float = float(os.getenv("LLM_COOLDOWN_S", "600"))
    # Time limits for one question, the whole chain included. When generation
    # runs out, the answer falls back to the cited excerpt; when verification
    # runs out, the generated answer is kept unverified. Keeps the chat well
    # under the gateway's 180 s / nginx's 200 s limits on a slow free tier.
    LLM_ANSWER_BUDGET_S: float = float(os.getenv("LLM_ANSWER_BUDGET_S", "45"))
    LLM_VERIFY_BUDGET_S: float = float(os.getenv("LLM_VERIFY_BUDGET_S", "15"))
    # In a chain, a cloud model gets this long while another one can still take over:
    # a free tier that answers in 1 s most of the time sometimes holds a call for 20 s.
    LLM_FAILOVER_S: float = float(os.getenv("LLM_FAILOVER_S", "8"))
    # IT ticket handling suggestions: past this the per-category checklist is
    # returned, well under nginx's 60 s limit for /api/it-requests.
    # Load models and touch Qdrant/Neo4j right after start (app/warmup.py).
    AI_WARMUP_ON_START: bool = os.getenv("AI_WARMUP_ON_START", "true").lower() in ("1", "true", "yes")
    TICKET_SUGGEST_BUDGET_S: float = float(os.getenv("TICKET_SUGGEST_BUDGET_S", "40"))
    # May the text of an IT ticket (masked, app/pii.py) go to an outside LLM?
    # false: only a local model (provider "local") reads tickets; without one,
    # classification stays with the rules and the IT staff get the checklist.
    TICKET_EXTERNAL_AI: bool = os.getenv("TICKET_EXTERNAL_AI", "true").lower() in ("1", "true", "yes")
    TICKET_HELP_BUDGET_S: float = float(os.getenv("TICKET_HELP_BUDGET_S", "40"))
    # The upload form's proposals (app/document_fields.py): time for the model's reply.
    FIELD_SUGGEST_BUDGET_S: float = float(os.getenv("FIELD_SUGGEST_BUDGET_S", "25"))
    # Whose knowledge base this is: tells the company's own documents from another company's.
    COMPANY_NAME: str = os.getenv("COMPANY_NAME", "")
    # Company domains masked before ticket text leaves the machine, comma-separated.
    INTERNAL_DOMAINS: str = os.getenv("INTERNAL_DOMAINS", "congty.vn")
    DEEPSEEK_API_KEY: str = _secret("DEEPSEEK_API_KEY", "")
    GROQ_API_KEY: str = _secret("GROQ_API_KEY", "")
    OPENROUTER_API_KEY: str = _secret("OPENROUTER_API_KEY", "")
    # Claude through the Anthropic API (console.anthropic.com, billed per token;
    # a claude.ai Pro subscription does not include API access).
    ANTHROPIC_API_KEY: str = _secret("ANTHROPIC_API_KEY", "")
    # Claude's thinking cannot be switched off on current models; "low" keeps a
    # short cited answer cheap. Raise to "medium" if answers lose quality.
    ANTHROPIC_EFFORT: str = os.getenv("ANTHROPIC_EFFORT", "low")
    # Providers allowed per document sensitivity (app/llm_policy.py, ADR 0004).
    # Free tiers that may keep prompts (openrouter) and providers not yet assessed
    # for cross-border transfer (deepseek) only see public documents.
    LLM_ALLOWED_PROVIDERS: str = os.getenv(
        "LLM_ALLOWED_PROVIDERS",
        "mat=local;noi_bo=local,groq,gemini,anthropic,openai;cong_khai=*",
    )
    # Passages the LLM reads (the gate and margin still decide which qualify);
    # the answer keeps only the ones it cites. Extractive answers use fewer.
    LLM_EVIDENCE: int = int(os.getenv("LLM_EVIDENCE", "5"))
    # It reads those passages whole, then the rest of the article around the first
    # LLM_SECTION_HITS of them, up to LLM_CONTEXT_CHARS in all.
    LLM_SECTION_HITS: int = int(os.getenv("LLM_SECTION_HITS", "2"))
    LLM_CONTEXT_CHARS: int = int(os.getenv("LLM_CONTEXT_CHARS", "9000"))
    # Second LLM pass that checks the answer against the cited context.
    LLM_VERIFY_ANSWERS: bool = os.getenv("LLM_VERIFY_ANSWERS", "true").lower() in ("1", "true", "yes")

    # Topic rules tuned on the sample corpus (see app/answer_rules.py).
    ANSWER_DOMAIN_RULES: bool = os.getenv("ANSWER_DOMAIN_RULES", "false").lower() in ("1", "true", "yes")

    # Input limits (app/guardrails.py, OWASP LLM10). The backend gateway applies
    # the same values; a longer question is rejected, not truncated. 2000 = the
    # chat box maxLength and the ai_audit_logs.query_text column.
    MAX_QUERY_CHARS: int = int(os.getenv("MAX_QUERY_CHARS", "2000"))
    MAX_HISTORY_MESSAGES: int = int(os.getenv("MAX_HISTORY_MESSAGES", "8"))
    MAX_HISTORY_CHARS: int = int(os.getenv("MAX_HISTORY_CHARS", "2000"))

    # Shared secret for backend -> AI service calls; empty disables the check.
    INTERNAL_API_TOKEN: str = _secret("INTERNAL_API_TOKEN", "")
    CORS_ALLOWED_ORIGINS: list = [
        origin.strip()
        for origin in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000").split(",")
        if origin.strip()
    ]

    # Neo4j Graph Database Configuration
    NEO4J_URI: str = os.getenv(
        "NEO4J_URI",
        "bolt://localhost:7687"
    )
    NEO4J_USER: str = os.getenv(
        "NEO4J_USER",
        "neo4j"
    )
    NEO4J_PASSWORD: str = _secret("NEO4J_PASSWORD", "eakwp-neo4j")
    NEO4J_DATABASE: str = os.getenv(
        "NEO4J_DATABASE",
        "neo4j"
    )

    # GraphRAG: đồng bộ chunk upload vào Neo4j và trộn ứng viên graph với vector.
    # Tắt mặc định để test/CLI chạy được khi không có Neo4j; compose bật true.
    GRAPH_ENABLED: bool = os.getenv("GRAPH_ENABLED", "false").lower() in ("1", "true", "yes")
    # Research endpoints (/eval, /knowledge-graph loaders and stats). The backend
    # never calls them; compose turns them off, tests and the CLI keep them.
    RESEARCH_API_ENABLED: bool = os.getenv("RESEARCH_API_ENABLED", "true").lower() in ("1", "true", "yes")
    # Graph documents the chat API may cite. Empty (default) = the whole KB:
    # uploads, KB1 PDFs and KB2 web pages; each citation carries its
    # source_type/source_uri. "upload" restricts the graph to uploaded documents.
    CHAT_GRAPH_SOURCE_TYPE: str = os.getenv("CHAT_GRAPH_SOURCE_TYPE", "")
    GRAPH_SEARCH_LIMIT: int = int(os.getenv("GRAPH_SEARCH_LIMIT", "8"))
    GRAPH_RRF_WEIGHT: float = float(os.getenv("GRAPH_RRF_WEIGHT", "0.2"))
    # Top vector chunks used as starting points for graph traversal.
    GRAPH_EXPAND_SEEDS: int = int(os.getenv("GRAPH_EXPAND_SEEDS", "5"))
    # Skip entities mentioned by more chunks than this during traversal.
    GRAPH_MAX_ENTITY_DF: int = int(os.getenv("GRAPH_MAX_ENTITY_DF", "25"))
    GRAPH_ENTITY_MIN_SCORE: float = float(os.getenv("GRAPH_ENTITY_MIN_SCORE", "0.9"))
    # Ignore MENTIONS below this extraction confidence (0.6 = accent-free/OCR match, heading).
    # 0.7 measured on the 26-question set: hybrid MRR 0.669 -> 0.745, graph 0.222 -> 0.296.
    GRAPH_MIN_MENTION_CONFIDENCE: float = float(os.getenv("GRAPH_MIN_MENTION_CONFIDENCE", "0.7"))
    # Keyword (full-text) search over graph chunks, for questions that name no
    # entity; KB1/KB2 chunks are not in Qdrant, so this is their only lexical path.
    GRAPH_TEXT_SEARCH: bool = os.getenv("GRAPH_TEXT_SEARCH", "true").lower() in ("1", "true", "yes")
    # Semantic search over graph chunks (vector index chunk_embedding), for
    # questions worded differently from the text ("đi muộn" / "đi trễ").
    GRAPH_VECTOR_SEARCH: bool = os.getenv("GRAPH_VECTOR_SEARCH", "true").lower() in ("1", "true", "yes")
    GRAPH_VECTOR_MIN_SCORE: float = float(os.getenv("GRAPH_VECTOR_MIN_SCORE", "0.0"))
    # A question that names a document ("Theo Nội quy lao động, ...") is answered
    # from that document only (app/document_scope.py).
    DOCUMENT_SCOPE: bool = os.getenv("DOCUMENT_SCOPE", "true").lower() in ("1", "true", "yes")

    # /chat/ask đi qua tác tử dựa trên luật (app/agent); false = gọi thẳng RAGService.
    AGENT_ENABLED: bool = os.getenv("AGENT_ENABLED", "true").lower() in ("1", "true", "yes")

settings = Settings()
