import sounddevice as sd
import numpy as np
import whisper
import requests
from datetime import datetime
import os

# ===== CONFIG =====
CHUNK_SECONDS = 45       # how long each recorded chunk is
WHISPER_MODEL = "small"  # "tiny" / "base" / "small" / "medium" / "large"
LANGUAGE = "he"          # Hebrew
OLLAMA_MODEL = "llama3.2:3b"

TARGET_SR = 16000        # Whisper expects 16kHz mono
TRANSCRIPT_FILE = "transcript.txt"
NOTES_FILE = "notes.md"
# ===================


def resample_to_16k(audio, orig_sr):
    """Simple linear resample to 16kHz mono."""
    if orig_sr == TARGET_SR:
        return audio.astype(np.float32)

    # audio is 1D mono
    duration = audio.shape[0] / orig_sr
    target_len = int(duration * TARGET_SR)
    x_old = np.linspace(0, 1, audio.shape[0], endpoint=False)
    x_new = np.linspace(0, 1, target_len, endpoint=False)
    audio_16k = np.interp(x_new, x_old, audio)
    return audio_16k.astype(np.float32)


def setup_loopback_output_device():
    """Configure default output device as a loopback source using WASAPI."""
    hostapis = [sd.query_hostapis(i)["name"] for i in range(sd.hostapi_count())]
    print("[+] Available host APIs:", hostapis)

    # We really want Windows WASAPI
    wasapi_index = None
    for i in range(sd.hostapi_count()):
        if "WASAPI" in sd.query_hostapis(i)["name"]:
            wasapi_index = i
            break

    if wasapi_index is None:
        raise RuntimeError(
            "Windows WASAPI host API not found. "
            "Loopback recording works only with WASAPI. "
            "You may need to use the 'Stereo Mix' / virtual-cable method instead."
        )

    # Use WASAPI as default host API
    sd.default.hostapi = wasapi_index
    hostinfo = sd.query_hostapis(sd.default.hostapi)
    default_output = hostinfo["default_output_device"]

    if default_output is None or default_output < 0:
        raise RuntimeError("Could not find a default output device for WASAPI.")

    dev_info = sd.query_devices(default_output, "output")
    print(f"[+] Using output device for loopback: {dev_info['name']}")
    return default_output, int(dev_info["default_samplerate"])


def load_whisper_model():
    print(f"[+] Loading Whisper model: {WHISPER_MODEL} (first time can take a bit)")
    model = whisper.load_model(WHISPER_MODEL)
    print("[+] Whisper ready")
    return model


def record_chunk_from_output(output_device, output_sr):
    print(f"\n[🎧] Recording {CHUNK_SECONDS} seconds from PC output (loopback)... (Ctrl+C to stop)")

    # WASAPI loopback settings
    wasapi_settings = sd.WasapiSettings(loopback=True)

    frames = int(CHUNK_SECONDS * output_sr)

    # 1 channel mono; WASAPI will mix down
    recording = sd.rec(
        frames,
        samplerate=output_sr,
        channels=1,
        dtype="float32",
        device=output_device,
        extra_settings=wasapi_settings,
    )
    sd.wait()
    audio = recording.flatten()
    print(f"[🎧] Captured {len(audio)} samples at {output_sr} Hz")
    return audio, output_sr


def transcribe_hebrew(model, audio_16k):
    print("[📝] Transcribing chunk...")
    result = model.transcribe(
        audio_16k,
        language=LANGUAGE,
        fp16=False  # safer on CPUs
    )
    text = result.get("text", "").strip()
    print("[📝] Transcript:", text[:80] + ("..." if len(text) > 80 else ""))
    return text


def ask_ollama_for_notes(transcript_text):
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

    print("[🤖] Asking Ollama for notes...")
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
        print("[🤖] Got notes from Ollama.")
        return content or "לא התקבלו הערות מהמודל."
    except Exception as e:
        print("[❌] Error talking to Ollama:", e)
        return "הייתה בעיה בתקשורת עם המודל המקומי (Ollama)."


def append_to_file(filename, text):
    with open(filename, "a", encoding="utf-8") as f:
        f.write(text + "\n")


def main():
    # Prepare files with header
    if not os.path.exists(TRANSCRIPT_FILE):
        append_to_file(TRANSCRIPT_FILE, "=== TRANSCRIPT START ===\n")
    if not os.path.exists(NOTES_FILE):
        append_to_file(NOTES_FILE, "# Class Notes\n")

    # Configure loopback device
    output_dev, output_sr = setup_loopback_output_device()

    model = load_whisper_model()

    print("\n[READY] Play your class on the PC (YouTube, Zoom, etc.).")
    print("       The script is listening to the SPEAKER output via loopback.")
    print("       To stop the script, press Ctrl+C in this window.\n")

    chunk_index = 1

    try:
        while True:
            raw_audio, orig_sr = record_chunk_from_output(output_dev, output_sr)
            audio_16k = resample_to_16k(raw_audio, orig_sr)
            transcript = transcribe_hebrew(model, audio_16k)

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # Save raw transcript
            transcript_block = (
                f"\n---\n"
                f"[{timestamp}] Chunk #{chunk_index}\n"
                f"{transcript}\n"
            )
            append_to_file(TRANSCRIPT_FILE, transcript_block)

            # Get notes + explanations from local LLM
            notes = ask_ollama_for_notes(transcript)

            notes_block = (
                f"\n---\n"
                f"## קטע {chunk_index} – {timestamp}\n\n"
                f"**תמלול מקוצר:**\n\n"
                f"{transcript}\n\n"
                f"**הערות והסבר מה-AI:**\n\n"
                f"{notes}\n"
            )
            append_to_file(NOTES_FILE, notes_block)

            print(f"[✔] Saved chunk #{chunk_index} to {TRANSCRIPT_FILE} and {NOTES_FILE}")
            chunk_index += 1

    except KeyboardInterrupt:
        print("\n[👋] Stopped by user. Files saved:")
        print(f" - {TRANSCRIPT_FILE}")
        print(f" - {NOTES_FILE}")


if __name__ == "__main__":
    main()
