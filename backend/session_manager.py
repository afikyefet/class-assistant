import json
import os
from datetime import datetime
from typing import List, Optional
from dataclasses import dataclass, asdict
from typing import List


@dataclass
class TranscriptChunk:
    index: int
    timestampStart: str
    timestampEnd: str
    transcript: str
    notes: str


@dataclass
class Session:
    id: str
    title: str
    createdAt: str
    status: str  # "recording" | "stopped"
    language: str
    chunks: List[TranscriptChunk]
    
    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "createdAt": self.createdAt,
            "status": self.status,
            "language": self.language,
            "chunks": [
                {
                    "index": c.index,
                    "timestampStart": c.timestampStart,
                    "timestampEnd": c.timestampEnd,
                    "transcript": c.transcript,
                    "notes": c.notes
                }
                for c in self.chunks
            ]
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            id=data["id"],
            title=data["title"],
            createdAt=data["createdAt"],
            status=data["status"],
            language=data.get("language", "he"),
            chunks=[
                TranscriptChunk(
                    index=c["index"],
                    timestampStart=c["timestampStart"],
                    timestampEnd=c["timestampEnd"],
                    transcript=c["transcript"],
                    notes=c["notes"]
                )
                for c in data.get("chunks", [])
            ]
        )


class SessionManager:
    def __init__(self, storage_dir: str = "sessions"):
        # Use absolute path to ensure we can create the directory
        if not os.path.isabs(storage_dir):
            # Get the directory where this file is located
            backend_dir = os.path.dirname(os.path.abspath(__file__))
            self.storage_dir = os.path.join(backend_dir, storage_dir)
        else:
            self.storage_dir = storage_dir
        os.makedirs(self.storage_dir, exist_ok=True)
    
    def _get_session_path(self, session_id: str) -> str:
        return os.path.join(self.storage_dir, f"{session_id}.json")
    
    def create_session(self, session_id: str, title: str, language: str = "he") -> Session:
        session = Session(
            id=session_id,
            title=title,
            createdAt=datetime.now().isoformat(),
            status="stopped",
            language=language,
            chunks=[]
        )
        self._save_session(session)
        return session
    
    def _save_session(self, session: Session):
        path = self._get_session_path(session.id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(session.to_dict(), f, ensure_ascii=False, indent=2)
    
    def get_session(self, session_id: str) -> Optional[Session]:
        path = self._get_session_path(session_id)
        if not os.path.exists(path):
            return None
        
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return Session.from_dict(data)
    
    def update_session_status(self, session_id: str, status: str):
        session = self.get_session(session_id)
        if session:
            session.status = status
            self._save_session(session)
    
    def add_chunk(self, session_id: str, chunk: TranscriptChunk):
        session = self.get_session(session_id)
        if session:
            session.chunks.append(chunk)
            self._save_session(session)
    
    def list_sessions(self) -> List[Session]:
        sessions = []
        if not os.path.exists(self.storage_dir):
            return sessions
        
        for filename in os.listdir(self.storage_dir):
            if filename.endswith(".json"):
                session_id = filename[:-5]  # Remove .json
                session = self.get_session(session_id)
                if session:
                    sessions.append(session)
        
        # Sort by creation date (newest first)
        sessions.sort(key=lambda s: s.createdAt, reverse=True)
        return sessions
    
    def delete_session(self, session_id: str) -> bool:
        path = self._get_session_path(session_id)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False

