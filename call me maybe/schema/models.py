"""Pydantic models for input files and output records."""

from typing import Any, Literal

from pydantic import BaseModel, Field, StrictStr


class ParameterSpec(BaseModel):
    """Schema for one function parameter."""

    type: Literal["string", "number", "integer", "boolean"]
    enum: list[Any] | None = None


class FunctionDefinition(BaseModel):
    """Schema for a function definition entry."""

    name: str = Field(min_length=1)
    description: str = ""
    parameters: dict[str, ParameterSpec] = Field(default_factory=dict)


class PromptEntry(BaseModel):
    """Schema for one entry of the prompts file."""

    prompt: StrictStr


class ResultEntry(BaseModel):
    """Output record with the exact required keys."""

    prompt: str
    name: str
    parameters: dict[str, str | int | float | bool]
