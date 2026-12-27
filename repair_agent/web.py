"""Local review UI. All requests are mock simulations; no telephony integration."""
from pathlib import Path
import uuid, os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from .runner import run_batch, scenarios
from .models import Scenario

ROOT=Path(__file__).resolve().parents[1]
app=FastAPI(title="ServiceFlow · Voice AI Agent",version="1.0.0")
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")

class RunRequest(BaseModel):
    case_id: str | None = None
    custom_key: str | None = None
    custom_text: str | None = Field(default=None,max_length=1500)

@app.get("/")
def home(): return FileResponse(ROOT/"static/index.html")

@app.get("/api/scenarios")
def list_scenarios(): return [s.model_dump() for s in scenarios()]

@app.post("/api/run")
def run(req:RunRequest):
    chosen=None
    if req.case_id:
        chosen=[s for s in scenarios() if s.id==req.case_id]
        if not chosen: raise HTTPException(404,"Unknown scenario")
    if req.custom_text is not None:
        if not chosen: raise HTTPException(400,"Choose a scenario before editing")
        chosen=[chosen[0].model_copy(update={"id":"custom","title":"Custom simulation","key":req.custom_key,"turns":[req.custom_text] if req.custom_text else [],"expected":None,"expected_action":None})]
    try:
        return run_batch(ROOT/"runs"/("ui-"+uuid.uuid4().hex[:12]),chosen)
    except Exception as exc:
        raise HTTPException(503,detail=f"Simulation could not start ({type(exc).__name__}). Check configured database or model credentials.") from exc
