"""Tables owned by the Assistant service.

They use their OWN registry (AssistantBase), not the shared Base, because knowledge_chunks needs the
pgvector extension. Keeping them separate means: if pgvector is missing, only the assistant is switched
off — the normal tables are still created and the rest of the app works.
Links to other services (plan_id, uploaded_by) are plain integers, never foreign keys.
"""
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (JSON, Boolean, Computed, DateTime, ForeignKey, Index, Integer, String, Text,
                        UniqueConstraint, func)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.core.config import settings


class AssistantBase(DeclarativeBase):
    """Registry for the assistant's tables only (created separately at startup)."""


class KnowledgeDocument(AssistantBase):
    """One uploaded PDF/DOCX (policy wording, T&C, claim guidelines, FAQ...)."""
    __tablename__ = "knowledge_documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    original_filename: Mapped[str] = mapped_column(String(255))
    stored_filename: Mapped[str] = mapped_column(String(64))  # random name on disk
    plan_id: Mapped[int | None] = mapped_column(Integer, index=True)  # None = applies to every plan
    doc_type: Mapped[str] = mapped_column(String(30))  # policy_wording, terms, claim_guidelines, faq, underwriting
    version: Mapped[str] = mapped_column(String(20), default="1.0")
    status: Mapped[str] = mapped_column(String(12), default="PROCESSING")  # PROCESSING, READY, FAILED
    error: Mapped[str | None] = mapped_column(Text)
    warnings: Mapped[list] = mapped_column(JSON, default=list)  # e.g. "Page 3 has no text (scanned?) - skipped"
    pages: Mapped[int] = mapped_column(Integer, default=0)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)  # False once a newer version is uploaded
    uploaded_by: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class KnowledgeChunk(AssistantBase):
    """A ~2000-character piece of a document, with its embedding and keyword index."""
    __tablename__ = "knowledge_chunks"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Same service, so a real foreign key is fine here: deleting a document deletes its chunks
    document_id: Mapped[int] = mapped_column(ForeignKey("knowledge_documents.id", ondelete="CASCADE"), index=True)
    plan_id: Mapped[int | None] = mapped_column(Integer, index=True)
    doc_type: Mapped[str] = mapped_column(String(30))
    version: Mapped[str] = mapped_column(String(20))
    page: Mapped[int] = mapped_column(Integer, default=1)
    section: Mapped[str] = mapped_column(String(200), default="")
    content: Mapped[str] = mapped_column(Text)
    embedding = mapped_column(Vector(settings.EMBED_DIM))
    # Keyword-search column, filled automatically by PostgreSQL from section (weight A) + content (weight B)
    tsv = mapped_column(
        TSVECTOR,
        Computed(
            "setweight(to_tsvector('english'::regconfig, coalesce(section, '')), 'A') || "
            "setweight(to_tsvector('english'::regconfig, content), 'B')",
            persisted=True,
        ),
    )

    __table_args__ = (
        # HNSW = fast "nearest neighbour" index for vectors; cosine distance (<=>)
        Index("ix_knowledge_chunks_embedding", "embedding", postgresql_using="hnsw",
              postgresql_with={"m": 16, "ef_construction": 64},
              postgresql_ops={"embedding": "vector_cosine_ops"}),
        # GIN = fast index for full-text (keyword) search
        Index("ix_knowledge_chunks_tsv", "tsv", postgresql_using="gin"),
    )


class WaitingRule(AssistantBase):
    """Waiting periods per plan, e.g. Family Health Shield / cataract / 730 days.
    Checked in Python (apply_hard_rules), never left to the AI model."""
    __tablename__ = "waiting_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(Integer, index=True)
    rule_name: Mapped[str] = mapped_column(String(50))  # "general", "cataract", "pre-existing", ...
    days: Mapped[int] = mapped_column(Integer)
    accident_exempt: Mapped[bool] = mapped_column(Boolean, default=False)

    __table_args__ = (UniqueConstraint("plan_id", "rule_name", name="uq_waiting_rule_plan_name"),)
