"""Request/response shapes for the Assistant service (Pydantic models)."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DocType = Literal["policy_wording", "terms", "claim_guidelines", "faq", "underwriting"]
Verdict = Literal["likely_covered", "not_covered", "unclear"]


# ---------- Knowledge documents (admin) ----------
class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    original_filename: str
    plan_id: int | None
    plan_name: str | None = None  # filled in from the Policy service; None = "All plans"
    doc_type: str
    version: str
    status: str
    error: str | None
    warnings: list[str]
    pages: int
    chunk_count: int
    is_active: bool
    created_at: datetime


class ReindexOut(BaseModel):
    documents: int
    chunks: int
    failed: int


# ---------- Search (admin debug) ----------
class SearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=500)
    plan_ids: list[int] | None = None  # None = search every plan
    limit: int = Field(default=5, ge=1, le=20)


class SearchHit(BaseModel):
    chunk_id: int
    document_id: int
    document_title: str
    plan_id: int | None
    doc_type: str
    page: int
    section: str
    content: str
    vector_rank: int | None    # position in the meaning-based list (1 = best), None = not in top 20
    keyword_rank: int | None   # position in the keyword list
    vector_distance: float | None  # cosine distance: 0 = same meaning, 2 = opposite
    score: float               # RRF score used for the final order


# ---------- Coverage check / chat (client) ----------
class ChatTurn(BaseModel):
    """One earlier message of the conversation, so follow-up questions ("what about my father?") make sense."""
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class CoverageCheckIn(BaseModel):
    situation: str = Field(min_length=10, max_length=1000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=6)  # last few messages, oldest first


class Citation(BaseModel):
    document: str
    section: str
    page: int


class PolicyAnswer(BaseModel):
    purchase_id: int
    policy_number: str | None
    policy_name: str
    verdict: Verdict
    reason: str
    citations: list[Citation]
    relevant: bool  # False = this kind of policy has nothing to do with the question (e.g. car policy for a fever)


class CoverageCheckOut(BaseModel):
    answer: str                # the conversational answer, shown first
    key_points: list[str]
    next_steps: list[str]
    sources: list[Citation]    # documents the answer is based on
    results: list[PolicyAnswer]  # one per active policy: relevant ones first
    message: str | None = None   # e.g. "You have no active policies"
    disclaimer: str


# What the AI model must return (sent to the model as a JSON schema; checked by Pydantic).
# Kept separate from the API response: the model only gives chunk NUMBERS, Python turns them into citations.
class LLMPolicyVerdict(BaseModel):
    # Field order matters: the model fills the JSON in this order, so it writes its reasoning first and
    # only then the verdict - this keeps the verdict consistent with the reason.
    purchase_id: int
    reason: str
    citations: list[int]  # extract numbers [1]..[n] the reason is based on
    waiting_rule: str     # a rule name listed for that policy, or "none"
    person_covered: Literal["yes", "no", "unknown"]
    is_accident: bool
    relevant: bool
    verdict: Verdict


class LLMStandaloneQuestion(BaseModel):
    """Step 0 (only when there is earlier conversation): the latest message rewritten so it makes sense alone."""
    question: str


class LLMVerdicts(BaseModel):
    """Step 1 (decide): one verdict per policy."""
    results: list[LLMPolicyVerdict]


class LLMChatAnswer(BaseModel):
    """Step 2 (explain): the chat answer, written AFTER the verdicts are final, so it always agrees with them."""
    about_insurance: bool  # False = off-topic message (e.g. "capital of France?"): no policy cards are shown as relevant
    answer: str
    key_points: list[str]
    next_steps: list[str]
    citations: list[int]
