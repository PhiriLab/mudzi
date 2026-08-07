from mudzi.ppil import Event, PPIL, ai_completed

class Recorder:
    def __init__(self):
        self.events = []
    def capture(self, event):
        self.events.append(event)

def test_ppil_fails_closed_without_consent():
    backend = Recorder()
    ppil = PPIL(backend)
    assert ppil.capture(Event("mudzi.workflow_started", {"stage": "discovery"})) is False
    assert backend.events == []

def test_ppil_allows_safe_metadata_with_consent():
    backend = Recorder()
    ppil = PPIL(backend, consent=True)
    assert ppil.capture(ai_completed(provider="openai", model="example", latency_ms=50, input_tokens=10, output_tokens=20, succeeded=True)) is True
    assert len(backend.events) == 1

def test_ppil_rejects_clinical_or_prompt_payload_keys():
    backend = Recorder()
    ppil = PPIL(backend, consent=True)
    assert ppil.capture(Event("mudzi.ai_request_completed", {"prompt_text": "sensitive"})) is False
    assert ppil.capture(Event("mudzi.workflow", {"patient_identifier": "123"})) is False
    assert backend.events == []
