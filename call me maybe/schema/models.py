"""Pydantic models for function definitions and output records."""

from pydantic import BaseModel


class ParameterSpec(BaseModel):
    """Schema for one function parameter."""

    type: str


class FunctionDefinition(BaseModel):
    """Schema for a function definition entry."""

    name: str
    description: str = ""
    parameters: dict[str, ParameterSpec] = {}
    returns: ParameterSpec | None = None


class FunctionCall(BaseModel):
    """Validated function call payload."""

    name: str
    arguments: dict[str, object]


class ResultEntry(BaseModel):
    """Output record with the exact required keys."""

    prompt: str
    name: str
    parameters: dict[str, object]
