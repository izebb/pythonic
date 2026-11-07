"""Request and response models: the public contract of the service."""

from typing import Any, Literal, get_args

from pydantic import BaseModel, ConfigDict, Field

Region = Literal["East", "North", "South", "West"]
Plan = Literal["basic", "premium", "standard"]
Contract = Literal["month-to-month", "one-year", "two-year"]
PaymentMethod = Literal["bank_transfer", "credit_card", "electronic_check", "paypal"]

# The model must have been trained on exactly these values (checked at load).
CATEGORIES = {
    "region": list(get_args(Region)),
    "plan": list(get_args(Plan)),
    "contract": list(get_args(Contract)),
    "payment_method": list(get_args(PaymentMethod)),
}


class Customer(BaseModel):
    """One customer as the CRM sends it. customer_id is echoed, not scored.

    Lax mode: pydantic also converts "34" or 34.0 to 34 and "yes", "true", 1
    to True. Strict types (StrictInt, StrictBool) would refuse them.
    """

    # Reject unknown fields, and reject inf and NaN in every float field.
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    customer_id: str | None = Field(default=None, pattern=r"^C\d{5}$")
    age: int = Field(ge=18, le=100)
    region: Region
    plan: Plan
    contract: Contract
    payment_method: PaymentMethod
    has_autopay: bool
    tenure_months: int = Field(ge=0, le=120)
    monthly_charges: float = Field(gt=0, le=1000)
    total_charges: float | None = Field(default=None, ge=0, le=120_000)
    support_tickets: int = Field(ge=0, le=100)
    logins_last_30d: int = Field(ge=0, le=1000)
    avg_session_minutes: float = Field(ge=0, le=1440)

    def features(self) -> dict[str, Any]:
        return self.model_dump(exclude={"customer_id"})


def batch_request_model(max_size: int) -> type[BaseModel]:
    """Return the batch request model with the configured size limit."""

    class BatchRequest(BaseModel):
        model_config = ConfigDict(extra="forbid")

        customers: list[Customer] = Field(min_length=1, max_length=max_size)

    return BatchRequest


class Prediction(BaseModel):
    customer_id: str | None
    churn_probability: float
    will_churn: bool


class PredictionResponse(Prediction):
    threshold: float
    model_version: str


class BatchResponse(BaseModel):
    model_version: str
    threshold: float
    n_customers: int
    n_flagged: int
    predictions: list[Prediction]


class Health(BaseModel):
    status: Literal["ok"]
    model_version: str


class Live(BaseModel):
    status: Literal["alive"]


class ModelInfo(BaseModel):
    model_name: str
    model_version: str
    trained_at: str
    n_train: int
    sha256: str
    manifest_sha256: str
    threshold: float
    threshold_rule: str
    features: list[str]
    metrics: dict[str, float]
    sklearn_version: str
    lightgbm_version: str
    max_batch_size: int


class ErrorDetail(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class ErrorBody(BaseModel):
    """Every error answer has this shape, whatever its status code."""

    error: str
    message: str
    request_id: str
    details: list[ErrorDetail] | None = None
