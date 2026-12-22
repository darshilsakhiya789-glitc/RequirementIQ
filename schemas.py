"""Pydantic defines the shape of each of the eight AI outputs."""
from typing import Literal
from pydantic import BaseModel, Field


class Requirement(BaseModel):
    id: str
    description: str
    status: Literal["stated", "suggested"]
    basis: str = Field(description="Original input evidence or reason for suggestion")


class Requirements(BaseModel):
    project_name: str
    actors: list[str]
    functional: list[Requirement]
    non_functional: list[Requirement]


class Gap(BaseModel):
    category: Literal["missing", "ambiguous"]
    question: str
    impact: str
    suggested_options: list[str]


class Gaps(BaseModel):
    items: list[Gap]


class UserStory(BaseModel):
    id: str
    actor: str
    goal: str
    benefit: str
    acceptance_criteria: list[str]
    requirement_ids: list[str]


class UserStories(BaseModel):
    items: list[UserStory]


class Column(BaseModel):
    name: str
    data_type: str
    constraint: str


class Table(BaseModel):
    name: str
    purpose: str
    columns: list[Column]
    requirement_ids: list[str]


class DatabaseDesign(BaseModel):
    tables: list[Table]
    relationships: list[str]
    assumptions: list[str]


class Endpoint(BaseModel):
    method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
    path: str
    purpose: str
    access: str
    request_fields: list[str]
    response_fields: list[str]
    requirement_ids: list[str]


class APIDesign(BaseModel):
    endpoints: list[Endpoint]
    assumptions: list[str]


class TestCase(BaseModel):
    id: str
    category: Literal["positive", "negative", "edge"]
    scenario: str
    expected_result: str
    requirement_ids: list[str]


class TestCases(BaseModel):
    items: list[TestCase]


class Milestone(BaseModel):
    id: str
    name: str
    tasks: list[str]
    depends_on: list[str]
    requirement_ids: list[str]


class Milestones(BaseModel):
    items: list[Milestone]


class Issue(BaseModel):
    severity: Literal["high", "medium", "low"]
    references: list[str]
    description: str
    suggestion: str


class Contradictions(BaseModel):
    issues: list[Issue]
    limitations: list[str]
