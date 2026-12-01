from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class CompanySettings(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field("WorkForge", min_length=1, max_length=200)
    legal_name: str = Field("", max_length=200)
    address: str = Field("", max_length=2000)
    email: EmailStr | None = None
    phone: str = Field("", max_length=40)
    website: HttpUrl | None = None
    tax_id: str = Field("", max_length=80)
    default_currency: str = Field("INR", pattern=r"^[A-Z]{3}$")


class ReminderSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool = True
    subscription_days: int = Field(30, ge=0, le=365)
    invoice_days: int = Field(7, ge=0, le=90)
    support_hours: int = Field(4, ge=0, le=168)
    asset_days: int = Field(30, ge=0, le=365)
