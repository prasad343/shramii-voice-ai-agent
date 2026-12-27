from typing import Literal, TypedDict, NotRequired
from pydantic import BaseModel, ConfigDict, Field

SLOTS = ("09:00-11:00", "11:00-13:00", "14:00-16:00", "16:00-18:00")
Slot = Literal["09:00-11:00","11:00-13:00","14:00-16:00","16:00-18:00"]

class Details(BaseModel):
    """Schema used by both LangChain structured extraction and JSONL data."""
    model_config = ConfigDict(extra="forbid")
    appliance_problem: str | None = Field(default=None, description="Customer's stated appliance issue; null if missing")
    landmark: str | None = Field(default=None, description="Customer's stated nearby landmark; null if missing")
    preferred_slot: Slot | None = Field(default=None, description="Exact allowed two-hour window only; no guesses")
    language: Literal["en","hi"] = "en"
    availability: Literal["available","unavailable","unknown"] = "unknown"
    urgency: bool = False
    do_not_call: bool = False
    question: str | None = None

class Scenario(BaseModel):
    id: str
    visit_id: str
    title: str
    key: str | None = None
    turns: list[str] = Field(default_factory=list)
    retry_key: str | None = None
    expected: str | None = None
    expected_action: str | None = None
    case: int = 0
    inject_fault: bool = False

class State(TypedDict):
    scenario: dict
    visit: dict
    run_id: str
    transcript: list[dict]
    call_response: NotRequired[str]
    details: NotRequired[dict]
    retrieved: NotRequired[list[str]]
    faq_answer: NotRequired[str | None]
    action: NotRequired[str]
    reason: NotRequired[str]
    human_required: NotRequired[bool]
    path: list[str]
