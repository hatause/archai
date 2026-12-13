from typing import Annotated, Literal, Self

from pydantic import BaseModel, EmailStr, Field, model_validator

Kind = Literal["academic_drawing", "technical_drawing", "axonometry", "composition", "model_photo"]
Category = Literal[
    "perspective",
    "proportions",
    "tone",
    "line_quality",
    "composition",
    "ellipses",
    "section_drawing",
    "cleanliness",
    "standards_gost",
]
Lang = Literal["ru", "kk", "en"]
Unit = Annotated[float, Field(ge=0, le=1)]


class Point(BaseModel):
    x: Unit
    y: Unit


class Annotation(BaseModel):
    type: Literal["point", "box", "line", "polyline", "ellipse"]
    points: list[Point] = Field(min_length=1, max_length=24)
    rx: Unit = 0
    ry: Unit = 0
    rotation: float = 0

    @model_validator(mode="after")
    def geometry(self) -> Self:
        n = len(self.points)
        if self.type == "polyline":
            if n < 2:
                raise ValueError("short path")
        elif n != (2 if self.type in ("line", "box") else 1):
            raise ValueError("wrong vertex count")
        if self.type == "ellipse" and not self.rx * self.ry:
            raise ValueError("missing axes")
        return self


class Anchor(BaseModel):
    id: str
    geometry: Annotation
    support: Unit
    angle: float


class Binding(BaseModel):
    issue_id: str
    anchor_id: str
    original: Annotation


class Issue(BaseModel):
    anchor_id: str | None = None
    id: str
    category: Category
    severity: Literal["low", "medium", "high"]
    title: str
    explanation: str
    annotation: Annotation


class Step(BaseModel):
    order: int
    action: str
    tool: str


class Exercise(BaseModel):
    task: str
    minutes: int = Field(gt=0)


class Advice(BaseModel):
    advice: str
    product_category: str


class Mark(BaseModel):
    criterion: Category
    points: int = Field(ge=0, le=100)
    maximum: int = Field(ge=1, le=100)


class AnalysisResult(BaseModel):
    overall_score: int = Field(ge=0, le=100)
    score_breakdown: list[Mark]
    issues: list[Issue]
    fix_plan: list[Step]
    exercises: list[Exercise] = Field(min_length=2, max_length=3)
    tool_advice: list[Advice]
    references_used: list[str]
    disclaimer: str
    quality_warning: str | None

    @model_validator(mode="after")
    def total(self) -> Self:
        if (
            sum(x.points for x in self.score_breakdown) != self.overall_score
            or sum(x.maximum for x in self.score_breakdown) != 100
            or any(x.points > x.maximum for x in self.score_breakdown)
        ):
            raise ValueError("invalid score")
        if len({i.id for i in self.issues}) != len(self.issues):
            raise ValueError("duplicate issue")
        return self


class Finding(BaseModel):
    issue_id: str
    status: Literal["improved", "persists", "unclear"]
    evidence: str = Field(min_length=1, max_length=500)


class Revisit(BaseModel):
    findings: list[Finding]


class Comparison(BaseModel):
    previous_id: str
    match: Literal["registered", "unverified", "recapture"]
    findings: list[Finding] = Field(default_factory=list)


class Result(AnalysisResult):
    alignment: Literal["perspective", "rotation", "unchanged", "off"] = "off"
    comparison: Comparison | None = None
    anchors: list[Anchor] = Field(default_factory=list)
    bindings: list[Binding] = Field(default_factory=list)
    id: str
    demo: bool
    fallback: bool
    kind: Kind
    image_url: str | None
    saved: bool


class Entry(BaseModel):
    email: EmailStr
    role: Literal["applicant", "student", "teacher", "bureau"]


class History(BaseModel):
    recapture: bool = False
    previous_id: str | None = None
    id: str
    kind: Kind
    date: str
    score: int
    skills: dict[str, int]
    demo: bool


class Progress(BaseModel):
    history: list[History]
    exercises: list[Exercise]
