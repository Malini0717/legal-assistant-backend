from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime
from enum import Enum

class DisputeDomain(str, Enum):
    CONSUMER = "consumer"
    EMPLOYMENT = "employment"
    TENANCY = "tenancy"
    CHECK_BOUNCE = "check_bounce"
    FAMILY = "family"
    OTHER = "other"

class OpponentType(str, Enum):
    INDIVIDUAL = "individual"
    COMPANY = "company"
    GOVERNMENT = "government"

class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    message: str
    session_id: str
    suggestions: List[str] = []
    retrieval_info: Dict = {}

class CaseAnalysisRequest(BaseModel):
    dispute_description: str
    claim_amount: float
    evidence_list: List[str]
    opponent_type: OpponentType = OpponentType.INDIVIDUAL
    domain: Optional[DisputeDomain] = None

class Strategy(BaseModel):
    name: str
    description: str
    success_probability: float = Field(ge=0.0, le=1.0)
    estimated_cost: float
    estimated_time_days: int
    stress_level: str  # low, medium, high
    risk_level: str    # low, medium, high
    expected_recovery: float
    net_gain: float
    steps: List[str] = []
    pros: List[str] = []
    cons: List[str] = []
    is_recommended: bool = False
    legal_basis: str = ""  # NEW: Legal justification for this strategy
    evaluation_scores: Dict = {}  # NEW: Multi-factor evaluation scores

class CaseAnalysis(BaseModel):
    session_id: str
    domain: str
    claim_amount: float
    evidence_score: Dict
    legal_readiness: int = Field(ge=0, le=100)
    strategies: List[Strategy]
    worth_it: Dict
    recommended_strategy: str
    recommendation_reasoning: Dict = {}  # NEW: Detailed reasoning for recommendation
    next_steps: List[str]
    retrieval_info: Dict = {}

class DocumentRequest(BaseModel):
    document_type: str  # legal_notice, complaint, reply, etc.
    case_details: Dict
    session_id: Optional[str] = None

class DocumentResponse(BaseModel):
    document_type: str
    content: str
    session_id: str
    format: str = "text"

class SearchQuery(BaseModel):
    query: str
    domain: Optional[DisputeDomain] = None
    limit: int = Field(default=5, ge=1, le=20)

class SearchResult(BaseModel):
    text: str
    source: str
    relevance_score: float
    domain: str
    metadata: Dict = {}

class SearchResponse(BaseModel):
    results: List[SearchResult]
    total_found: int
    query: str