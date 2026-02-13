from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.services.filecoin_lighthouse import pin_neural_fingerprint
from app.services.identity_hasher import neural_fingerprint
from app.services.neural_simulator import NeuralPulseSimulator
from app.services.state_store import IntentRecord, IntentStore

app = FastAPI(title="Biological-to-Digital Bridge", version="1.0.0")

simulator = NeuralPulseSimulator()
store = IntentStore()


class IntentRequest(BaseModel):
    intent_spike: bool = Field(default=True, description="Simulate intent spike")


class IntentResponse(BaseModel):
    neural_state: dict
    fingerprint: str
    cid: str | None
    pin_status: str
    pin_error: str | None


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/intent", response_model=IntentResponse)
def create_intent(payload: IntentRequest) -> IntentResponse:
    neural_state = simulator.generate(intent_spike=payload.intent_spike)
    fingerprint = neural_fingerprint(neural_state.raw)

    pin_result = pin_neural_fingerprint(fingerprint)

    record = IntentRecord(
        neural_state=neural_state.to_serializable(),
        fingerprint=fingerprint,
        cid=pin_result.cid,
        pin_status=pin_result.status,
        pin_error=pin_result.error,
    )
    store.save(record)

    return IntentResponse(**record.to_dict())


@app.get("/latest-intent", response_model=IntentResponse)
def latest_intent() -> IntentResponse:
    record = store.get_latest()
    if not record:
        raise HTTPException(status_code=404, detail="No intent recorded yet")
    return IntentResponse(**record.to_dict())
