from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class IssueCategory(str, Enum):
    BUG = "Bug"
    FEATURE_REQUEST = "Feature Request"
    HOW_TO = "How-To"
    PERFORMANCE = "Performance"
    BILLING = "Billing"
    INTEGRATION = "Integration"
    ONBOARDING = "Onboarding"
    DATA_LOSS = "Data Loss"


class Urgency(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class TriageOutput(BaseModel):
    product_area: str = Field(
        description="The product/module area affected by the ticket."
    )

    issue_category: IssueCategory = Field(
        description="The category of the customer issue."
    )

    urgency: Urgency = Field(
        description="The urgency level of the ticket."
    )

    reasoning: str = Field(
        description="Reasoning behind the classification and urgency."
    )

    knowledge_base_match: Optional[str] = Field(
        default=None,
        description="Relevant knowledge-base document or section, if one exists."
    )

    recommended_response_team: str = Field(
        description="The team that should handle the ticket."
    )

    draft_first_response: str = Field(
        description="The first response message that can be sent to the customer."
    )