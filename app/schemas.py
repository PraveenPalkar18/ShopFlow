from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from app.product_names import normalize_product_name


class RegisterInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginInput(BaseModel):
    email: EmailStr
    password: str


class UserOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    is_admin: bool


class ProductInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    price: float = Field(gt=0)
    stock: int = Field(ge=0)

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value: object) -> object:
        if isinstance(value, str):
            value = normalize_product_name(value)
            if not value:
                raise ValueError("Product name must not be blank")
        return value


class ProductOutput(ProductInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    active: bool


class CartInput(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, le=100)


class CartLine(BaseModel):
    product_id: int
    product_name: str
    quantity: int
    unit_price: float
    line_total: float


class CouponCreate(BaseModel):
    code: str = Field(min_length=3, max_length=32, pattern=r"^[A-Z0-9_-]+$")
    discount_type: Literal["percentage", "fixed"]
    discount_value: float = Field(gt=0, allow_inf_nan=False)
    expires_at: datetime | None = None
    max_redemptions: int | None = Field(default=None, gt=0)

    @field_validator("code", mode="before")
    @classmethod
    def normalize_code(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("expires_at")
    @classmethod
    def require_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.utcoffset() is None:
            raise ValueError("Coupon expiry must include a timezone")
        return value

    @model_validator(mode="after")
    def validate_discount(self) -> "CouponCreate":
        if self.discount_type == "percentage" and self.discount_value > 100:
            raise ValueError("Percentage discounts cannot exceed 100")
        return self


class CouponOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    discount_type: str
    discount_value: float
    active: bool
    expires_at: datetime | None
    max_redemptions: int | None
    redemption_count: int


class OrderCreate(BaseModel):
    coupon_code: str | None = Field(default=None, min_length=3, max_length=32)

    @field_validator("coupon_code", mode="before")
    @classmethod
    def normalize_coupon_code(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value


class OrderOutput(BaseModel):
    id: int
    status: str
    total: float
    subtotal: float
    discount_amount: float = 0
    coupon_code: str | None = None
    items: list[CartLine]
