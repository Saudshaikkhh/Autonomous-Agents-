from typing import List, Optional
from pydantic import BaseModel, Field

class AgentRequest(BaseModel):
    request: str = Field(
        ...,
        description="The natural language request for generating the business document.",
        example="Create a project plan for migrating our backend to microservices"
    )

class AgentResponse(BaseModel):
    status: str = Field(
        ...,
        description="Status of the operation. Usually 'success' or 'error'."
    )
    plan: List[str] = Field(
        default=[],
        description="The list of tasks planned by the agent."
    )
    reflection_notes: str = Field(
        ...,
        description="Notes from the self-reflection/check phase."
    )
    document_path: str = Field(
        ...,
        description="The relative or absolute file path to the generated .docx file."
    )
    summary: str = Field(
        ...,
        description="A short summary of what was generated in the document."
    )

class ErrorResponse(BaseModel):
    status: str = Field("error")
    message: str = Field(..., description="Details about the validation or processing error.")
