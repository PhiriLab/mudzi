"""Privacy-first product intelligence boundary for Mudzi."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Protocol, Union

PPILValue = Union[str, int, float, bool]
_FORBIDDEN_KEYS = (
    "prompt", "response", "patient", "service_user", "clinical_text", "diagnosis",
    "name", "email", "phone", "address", "identifier", "document", "content", "text",
)

@dataclass(frozen=True)
class Event:
    name: str
    properties: Mapping[str, PPILValue] = field(default_factory=dict)

class Backend(Protocol):
    def capture(self, event: Event) -> None: ...

class NoopBackend:
    def capture(self, event: Event) -> None:
        return None

class PPIL:
    def __init__(self, backend: Backend | None = None, *, consent: bool = False) -> None:
        self._backend = backend or NoopBackend()
        self._consent = consent

    def set_consent(self, granted: bool) -> None:
        self._consent = granted

    def capture(self, event: Event) -> bool:
        if not self._consent or not self._valid(event):
            return False
        self._backend.capture(event)
        return True

    @staticmethod
    def _valid(event: Event) -> bool:
        if not event.name or len(event.name) > 80:
            return False
        for key in event.properties:
            lowered = key.lower()
            if any(term in lowered for term in _FORBIDDEN_KEYS):
                return False
        return True

def ai_completed(*, provider: str, model: str, latency_ms: int, input_tokens: int, output_tokens: int, succeeded: bool) -> Event:
    return Event("mudzi.ai_request_completed", {
        "provider": provider,
        "model": model,
        "latency_ms": latency_ms,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "succeeded": succeeded,
    })
