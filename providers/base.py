from dataclasses import dataclass


@dataclass
class ProviderResult:
    """Normalized outcome returned by every external-provider adapter."""

    success: bool
    reference: str
    message: str = ""
    raw: dict | None = None
