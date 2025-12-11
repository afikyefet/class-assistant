import threading
import sounddevice as sd
import numpy as np
import whisper
import requests
from datetime import datetime
from typing import Optional, Union
import time

from session_manager import SessionManager, TranscriptChunk


# Configuration
CHUNK_SECONDS = 45
WHISPER_MODEL = "small"
LANGUAGE = "he"
OLLAMA_MODEL = "llama3.2:3b"
TARGET_SR = 16000


def resample_to_16k(audio, orig_sr):
    """Simple linear resample to 16kHz mono."""
    if orig_sr == TARGET_SR:
        return audio.astype(np.float32)
    
    duration = audio.shape[0] / orig_sr
    target_len = int(duration * TARGET_SR)
    x_old = np.linspace(0, 1, audio.shape[0], endpoint=False)
    x_new = np.linspace(0, 1, target_len, endpoint=False)
    audio_16k = np.interp(x_new, x_old, audio)
    return audio_16k.astype(np.float32)


def setup_device(device_id: Optional[Union[int, str]] = None):
    """Setup audio device - either WASAPI loopback or specified input device."""
    if device_id == "wasapi_loopback" or device_id is None:
        # Try WASAPI loopback
        hostapis = [sd.query_hostapis(i)["name"] for i in range(sd.hostapi_count())]
        wasapi_index = None
        for i in range(sd.hostapi_count()):
            if "WASAPI" in sd.query_hostapis(i)["name"]:
                wasapi_index = i
                break
        
        if wasapi_index is not None:
            sd.default.hostapi = wasapi_index
            hostinfo = sd.query_hostapis(wasapi_index)
            default_output = hostinfo["default_output_device"]
            if default_output is not None:
                dev_info = sd.query_devices(default_output, "output")
                return default_output, int(dev_info["default_samplerate"]), True
        
        # Fallback to default input if WASAPI not available
        default_input = sd.default.device[0] if sd.default.device[0] is not None else 0
        dev_info = sd.query_devices(default_input, "input")
        return default_input, int(dev_info["default_samplerate"]), False
    
    # Use specified input device
    dev_info = sd.query_devices(device_id, "input")
    return device_id, int(dev_info["default_samplerate"]), False


def transcribe_hebrew(model, audio_16k):
    """Transcribe audio using Whisper."""
    result = model.transcribe(
        audio_16k,
        language=LANGUAGE,
        fp16=False
    )
    return result.get("text", "").strip()


def ask_ollama_for_notes(transcript_text):
    """Get notes and explanations from Ollama."""
    if not transcript_text.strip():
        return "לא זוהה טקסט בקטע הזה."
    
    prompt = f"""
אני תלמיד בשיעור בעברית. הנה קטע מתוך מה שהמורה אמר:

\"\"\"{transcript_text}\"\"\"

1. תן סיכום קצר וברור של הקטע.
2. תסביר את הנושא במילים פשוטות כאילו אני תלמיד תיכון.
3. אם יש מושגים חשובים – רשום אותם ברשימת נקודות + הסבר קצר לכל מושג.
4. אם מתאים, הוסף 2–3 שאלות תרגול קצרות על החומר.

כתוב את הכל בעברית.
"""
    
    try:
        response = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "stream": False,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a helpful Hebrew study assistant for a high-school / college student."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            },
            timeout=120
        )
        response.raise_for_status()
        data = response.json()
        content = data.get("message", {}).get("content", "").strip()
        return content or "לא התקבלו הערות מהמודל."
    except Exception as e:
        print(f"[❌] Error talking to Ollama: {e}")
        return "הייתה בעיה בתקשורת עם המודל המקומי (Ollama)."


class RecordingWorker:
    def __init__(self, session_id: str, session_manager: SessionManager, device_id: Optional[int] = None):
        self.session_id = session_id
        self.session_manager = session_manager
        self.device_id = device_id
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.model = None
    
    def start(self):
        """Start the recording worker in a background thread."""
        if self.running:
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
    
    def stop(self):
        """Stop the recording worker."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
    
    def _run(self):
        """Main recording loop."""
        try:
            # Load Whisper model
            print(f"[+] Loading Whisper model: {WHISPER_MODEL}")
            self.model = whisper.load_model(WHISPER_MODEL)
            print("[+] Whisper ready")
            
            # Setup device
            device, sample_rate, is_loopback = setup_device(self.device_id)
            
            if is_loopback:
                print(f"[+] Using WASAPI loopback at {sample_rate} Hz")
            else:
                try:
                    dev_info = sd.query_devices(device, "input")
                    print(f"[+] Using input device: {dev_info['name']} at {sample_rate} Hz")
                except:
                    # Fallback if device lookup fails
                    print(f"[+] Using input device index {device} at {sample_rate} Hz")
            
            chunk_index = 1
            
            while self.running:
                try:
                    # Record chunk
                    frames = int(CHUNK_SECONDS * sample_rate)
                    
                    if is_loopback:
                        wasapi_settings = sd.WasapiSettings(loopback=True)
                        audio = sd.rec(
                            frames,
                            samplerate=sample_rate,
                            channels=1,
                            dtype="float32",
                            device=device,
                            extra_settings=wasapi_settings,
                        )
                    else:
                        audio = sd.rec(
                            frames,
                            samplerate=sample_rate,
                            channels=1,
                            dtype="float32",
                            device=device,
                        )
                    
                    sd.wait()
                    audio = audio.flatten()
                    
                    # Resample to 16kHz if needed
                    if sample_rate != TARGET_SR:
                        audio_16k = resample_to_16k(audio, sample_rate)
                    else:
                        audio_16k = audio.astype(np.float32)
                    
                    # Transcribe
                    transcript = transcribe_hebrew(self.model, audio_16k)
                    
                    # Get notes from Ollama
                    notes = ask_ollama_for_notes(transcript)
                    
                    # Create chunk
                    timestamp_start = datetime.now().isoformat()
                    # Estimate end time (roughly)
                    timestamp_end = datetime.now().isoformat()
                    
                    chunk = TranscriptChunk(
                        index=chunk_index,
                        timestampStart=timestamp_start,
                        timestampEnd=timestamp_end,
                        transcript=transcript,
                        notes=notes
                    )
                    
                    # Save to session
                    self.session_manager.add_chunk(self.session_id, chunk)
                    
                    print(f"[✔] Saved chunk #{chunk_index} for session {self.session_id}")
                    chunk_index += 1
                    
                except Exception as e:
                    print(f"[❌] Error in recording loop: {e}")
                    if self.running:
                        time.sleep(1)  # Brief pause before retrying
                    else:
                        break
        
        except Exception as e:
            print(f"[❌] Fatal error in recording worker: {e}")
            self.running = False

