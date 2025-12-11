from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Union
import uuid
from datetime import datetime
import threading
import json
import os

from session_manager import SessionManager
from recording_worker import RecordingWorker

app = FastAPI(title="Class Assistant API")

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # Vite default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

session_manager = SessionManager()
active_workers: dict[str, RecordingWorker] = {}


# Pydantic models
class SessionCreate(BaseModel):
    title: str
    language: str = "he"
    device_id: Optional[Union[int, str]] = None


class SessionSummary(BaseModel):
    id: str
    title: str
    createdAt: str
    status: str
    chunk_count: int


class TranscriptChunk(BaseModel):
    index: int
    timestampStart: str
    timestampEnd: str
    transcript: str
    notes: str


class Session(BaseModel):
    id: str
    title: str
    createdAt: str
    status: str
    language: str
    chunks: List[TranscriptChunk]


@app.get("/devices")
async def get_devices():
    """Get available audio input devices."""
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        result = []
        
        # Try WASAPI devices first (Windows loopback)
        wasapi_index = None
        try:
            for i in range(sd.hostapi_count()):
                hostapi_name = sd.query_hostapis(i)["name"]
                if "WASAPI" in hostapi_name:
                    wasapi_index = i
                    break
            
            # Add WASAPI output devices for loopback
            if wasapi_index is not None:
                sd.default.hostapi = wasapi_index
                hostinfo = sd.query_hostapis(wasapi_index)
                if hostinfo["default_output_device"] is not None:
                    output_dev = sd.query_devices(hostinfo["default_output_device"], "output")
                    result.append({
                        "id": "wasapi_loopback",
                        "name": f"{output_dev['name']} (Loopback)",
                        "type": "loopback",
                        "wasapi": True
                    })
        except Exception as e:
            print(f"[WARNING] Could not setup WASAPI loopback: {e}")
        
        # Add regular input devices
        try:
            for i, dev in enumerate(devices):
                if dev["max_input_channels"] > 0:
                    result.append({
                        "id": i,
                        "name": dev["name"],
                        "type": "input",
                        "wasapi": False
                    })
        except Exception as e:
            print(f"[WARNING] Error enumerating input devices: {e}")
        
        return result
    except Exception as e:
        print(f"[ERROR] Error getting devices: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error getting audio devices: {str(e)}")


@app.post("/session", response_model=SessionSummary)
async def create_session(session_data: SessionCreate):
    """Create a new recording session."""
    try:
        session_id = str(uuid.uuid4())
        session = session_manager.create_session(
            session_id=session_id,
            title=session_data.title,
            language=session_data.language
        )
        return SessionSummary(
            id=session.id,
            title=session.title,
            createdAt=session.createdAt,
            status=session.status,
            chunk_count=len(session.chunks)
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating session: {str(e)}")


@app.get("/session", response_model=List[SessionSummary])
async def list_sessions():
    """List all sessions."""
    sessions = session_manager.list_sessions()
    return [
        SessionSummary(
            id=s.id,
            title=s.title,
            createdAt=s.createdAt,
            status=s.status,
            chunk_count=len(s.chunks)
        )
        for s in sessions
    ]


@app.get("/session/{session_id}", response_model=Session)
async def get_session(session_id: str):
    """Get a full session by ID."""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return Session(
        id=session.id,
        title=session.title,
        createdAt=session.createdAt,
        status=session.status,
        language=session.language,
        chunks=[
            TranscriptChunk(
                index=c.index,
                timestampStart=c.timestampStart,
                timestampEnd=c.timestampEnd,
                transcript=c.transcript,
                notes=c.notes
            )
            for c in session.chunks
        ]
    )


@app.post("/session/{session_id}/start")
async def start_session(
    session_id: str, 
    device_id: Optional[str] = Query(None, alias="device_id")
):
    """Start recording for a session."""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session_id in active_workers:
        raise HTTPException(status_code=400, detail="Session is already recording")
    
    # Convert device_id string to proper type
    device_id_for_worker: Optional[Union[int, str]] = None
    if device_id == "wasapi_loopback":
        device_id_for_worker = "wasapi_loopback"
    elif device_id is not None and device_id != "":
        try:
            device_id_for_worker = int(device_id)
        except (ValueError, TypeError):
            device_id_for_worker = device_id
    
    # Start recording worker in background thread
    worker = RecordingWorker(session_id, session_manager, device_id_for_worker)
    active_workers[session_id] = worker
    worker.start()
    
    session_manager.update_session_status(session_id, "recording")
    return {"status": "recording", "session_id": session_id}


@app.post("/session/{session_id}/stop")
async def stop_session(session_id: str):
    """Stop recording for a session."""
    if session_id not in active_workers:
        raise HTTPException(status_code=400, detail="Session is not recording")
    
    worker = active_workers[session_id]
    worker.stop()
    del active_workers[session_id]
    
    session_manager.update_session_status(session_id, "stopped")
    return {"status": "stopped", "session_id": session_id}


@app.get("/session/{session_id}/status")
async def get_session_status(session_id: str):
    """Get current status of a session."""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {
        "id": session.id,
        "status": session.status,
        "chunk_count": len(session.chunks)
    }


@app.get("/session/{session_id}/chunks", response_model=List[TranscriptChunk])
async def get_session_chunks(session_id: str):
    """Get all chunks for a session."""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return [
        TranscriptChunk(
            index=c.index,
            timestampStart=c.timestampStart,
            timestampEnd=c.timestampEnd,
            transcript=c.transcript,
            notes=c.notes
        )
        for c in session.chunks
    ]


@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """Delete a session."""
    if session_id in active_workers:
        worker = active_workers[session_id]
        worker.stop()
        del active_workers[session_id]
    
    success = session_manager.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {"status": "deleted", "session_id": session_id}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

