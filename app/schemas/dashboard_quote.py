from pydantic import BaseModel, ConfigDict, Field, field_validator


class DashboardQuoteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    quote: str = Field(min_length=1, max_length=2000)
    author: str | None = Field(default=None, max_length=255)
    date: str | None = Field(default=None, max_length=100)
    is_active: bool = True

    @field_validator("author", "date", mode="before")
    @classmethod
    def blank_optional_values_are_missing(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class DashboardQuotePreferenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preference: str

    @field_validator("preference")
    @classmethod
    def validate_preference(cls, value):
        if value not in {"automatic", "page_load", "disabled"}:
            raise ValueError("Choose a valid dashboard quote preference")
        return value
