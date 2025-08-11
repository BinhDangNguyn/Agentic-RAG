from pydantic import BaseModel, Field
from typing import Literal, Optional

class Intent(BaseModel):
    name: Literal[
        "greet",
        "select_mos_version",
        "select_class",
        "ask_subjects",
        "provide_customer_info",
        "confirm_deposit",
        "confirm_payment",
        "confirm_sharing",
        "initiate_registration", # New intent for starting the registration process
        "complete_registration",
        "off_topic",
        "unknown"
    ] = "unknown"
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)

class SelectMOSVersionEntities(BaseModel):
    version: Optional[Literal["2019", "365"]] = None

class SelectClassEntities(BaseModel):
    class_code: Optional[str] = None # e.g., "80A", "80B"

class AskSubjectsEntities(BaseModel):
    subjects: Optional[str] = None # e.g., "3 môn", "Word và Excel"

class CustomerInfoEntities(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    school: Optional[str] = None
    dob: Optional[str] = None # DD/MM/YYYY
    cccd: Optional[str] = None
    address: Optional[str] = None

class LLMIntentAndEntities(BaseModel):
    intent: Intent
    entities: Optional[dict] = None # This will hold the specific entity model (e.g., SelectMOSVersionEntities.dict())
