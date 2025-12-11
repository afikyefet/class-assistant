import sounddevice as sd
import numpy as np
import whisper
import requests
from datetime import datetime
import os

# ===== CONFIG =====
SAMPLE_RATE = 16000      # Hz
CHUNK_SECONDS = 45       # how long each recorded chunk is
WHISPER_MODEL = "small"  # "tiny" / "base" / "small" / "medium" / "large"
LANGUAGE = "he"          # Hebrew
OLLAMA_MODEL = "llama3.2:3b"

TRANSCRIPT_FILE = "transcript.txt"
NOTES_FILE = "notes.md"
# ===================


def choose_input_device():
    print("[+] Available input devices:\n")
    devices = sd.query_devices()
    input_indices = []

    for i, dev in enumerate(devices):
        # Show only devices that have input channels
        if dev["max_input_channels"] > 0:
            input_indices.append(i)
            print(f"{i}: {dev['name']} (inputs: {dev['max_input_channels']})")

    print("\nChoose the device index that represents your *system audio* source.")
    print("For example: 'Stereo Mix', 'What U Hear', or 'CABLE Output / Input' from a virtual cable.")
    while True:
        try:
            idx = int(input("Device index: "))
            if 0 <= idx < len(devices) and devices[idx]["max_input_channels"] > 0:
                print(f"[+] Using device: {devices[idx]['name']}")
                sd.default.device = (idx, idx)  # (input, output) but we mainly care about input
                return
            else:
                print("Invalid index or device has no input channels. Try again.")
        except ValueError:
            print("Please enter a number.")


def load_whisper_model():
    print(f"[+] Loading Whisper model: {WHISPER_MODEL} (first time can take a bit)")
    model = whisper.load_model(WHISPER_MODEL)
    print("[+] Whisper ready")
    return model


def record_chunk():
    print(f"\n[🎧] Recording {CHUNK_SECONDS} seconds from the selected input... (Ctrl+C to stop)")
    audio = sd.rec(
        int(CHUNK_SECONDS * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32"
    )
    sd.wait()
    audio = audio.flatten()
    return audio


def transcribe_hebrew(model, audio):
    print("[📝] Transcribing chunk...")
    result = model.transcribe(
        audio,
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

    # Pick internal audio / system device
    choose_input_device()

    model = load_whisper_model()

    print("\n[READY] Play your class on the PC. The script is listening to the selected device.")
    print("[TIP] To stop the script, press Ctrl+C in this window.\n")

    chunk_index = 1

    try:
        while True:
            audio = record_chunk()
            transcript = transcribe_hebrew(model, audio)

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
