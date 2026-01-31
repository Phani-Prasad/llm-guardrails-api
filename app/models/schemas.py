"""
Data models and schemas for the Guardrails API
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum


class LLMProvider(str, Enum):
    OPENAI = "openai"
    GEMINI = "gemini"
    OLLAMA = "ollama"
    VLLM = "vllm"


class MessageRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class Message(BaseModel):
    role: MessageRole
    content: str


class LLMRequest(BaseModel):
    provider: LLMProvider
    model: str
    messages: List[Message]
    policy_id: str = "default"
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 1000
    metadata: Optional[Dict[str, Any]] = {}


class LLMResponse(BaseModel):
    content: str
    provider: str
    model: str
    usage: Dict[str, int]
    guardrails_applied: Dict[str, Any]
    violations: List[str] = []
    request_id: str


class PIIDetection(BaseModel):
    entity_type: str
    text: str
    start: int
    end: int
    score: float
    masked_text: str


class GuardrailsResult(BaseModel):
    passed: bool
    pii_detected: List[PIIDetection] = []
    prompt_injection_detected: bool = False
    output_valid: bool = True
    violations: List[str] = []
    masked_input: str
    masked_output: Optional[str] = None


class Policy(BaseModel):
    id: str
    name: str
    description: str
    enabled: bool
    pii_masking: Dict[str, Any]
    prompt_injection: Dict[str, Any]
    output_validation: Dict[str, Any]
    rate_limiting: Dict[str, Any]
    audit: Dict[str, Any]


class AuditLog(BaseModel):
    id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    request_id: str
    provider: str
    model: str
    policy_id: str
    user_id: Optional[str] = None
    input_text: str
    output_text: Optional[str] = None
    pii_detected: List[Dict[str, Any]] = []
    violations: List[str] = []
    latency_ms: float
    tokens_used: int
    status: str


class PolicyCreateRequest(BaseModel):
    name: str
    description: str
    enabled: bool = True
    pii_masking: Dict[str, Any]
    prompt_injection: Dict[str, Any]
    output_validation: Dict[str, Any]
    rate_limiting: Dict[str, Any]
    audit: Dict[str, Any]


class AuditQueryParams(BaseModel):
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    policy_id: Optional[str] = None
    provider: Optional[str] = None
    has_violations: Optional[bool] = None
    limit: int = 100
    offset: int = 0


class SystemStatus(BaseModel):
    status: str
    version: str
    uptime_seconds: float
    total_requests: int
    active_policies: int
    database_connected: bool
    redis_connected: bool
