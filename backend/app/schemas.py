from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)
    code: str = Field(default="", max_length=100_000)
    include_code: bool = True


class CodeRequest(BaseModel):
    code: str = Field(max_length=100_000)


class DebugSubmitRequest(BaseModel):
    code: str = Field(max_length=100_000)
    explanation: str = Field(default="", max_length=4000)


class TestCaseIn(BaseModel):
    kind: str = Field(pattern="^(public|hidden|debug)$")
    name: str = ""
    input_data: str = ""
    expected_output: str = ""
    order_index: int = 0


class ChallengeIn(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    slug: str | None = None
    difficulty: str = "easy"
    description: str
    input_format: str = ""
    output_format: str = ""
    constraints: str = ""
    examples: list[dict] = []
    supported_languages: list[str] = ["python"]
    time_limit_minutes: int = Field(default=60, ge=5, le=480)
    token_budget: int = Field(default=20000, ge=500, le=1_000_000)
    rubric: dict = {}
    starter_code: dict = {}
    reference_solution: dict = {}
    mock_naive_solution: dict = {}
    bug_config: dict = {}
    is_active: bool = True
    test_cases: list[TestCaseIn] | None = None


class CandidateIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2)
    password: str = Field(min_length=8)


class CandidateUpdate(BaseModel):
    full_name: str | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8)


class AssignmentIn(BaseModel):
    candidate_id: int
    challenge_id: int
    language: str = "python"
