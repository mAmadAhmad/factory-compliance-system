# src/nlp/validator.py
from typing import List, Literal
from pydantic import BaseModel, Field

class ComplianceRule(BaseModel):
    class_id: int = Field(..., description="Unique integer index assigned to the behavioral violation class (0 to 3).")
    behavior_domain: str = Field(..., description="The operational category name (e.g., Pedestrian Movement, Equipment Interaction).")
    unsafe_behavior: str = Field(..., description="Name of the non-compliant action or condition.")
    safe_behavior: str = Field(..., description="Name of the corresponding compliant pair.")
    observable_indicator: str = Field(..., description="The exact visual marker or physical boundary condition described in prose text.")
    policy_section_ref: str = Field(..., description="The definitive section identifier string string from the text (e.g., Section 3.3.2).")
    severity_tier: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = Field(..., description="Assigned baseline severity derived directly from the presence of WARNING or CRITICAL SAFETY NOTICE text elements.")
    rationale: str = Field(..., description="One sentence trace explaining why the severity and rule match the text conditions.")

class PolicySchema(BaseModel):
    facility_name: str = Field(..., description="Name of the target manufacturing facility.")
    document_id: str = Field(..., description="Official document identifier code.")
    rules: List[ComplianceRule] = Field(..., description="Array of extracted compliance behavioral classes.")