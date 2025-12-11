# Class Assistant UI – Design Draft (with Hebrew Support)

## 1. Goal

Build a simple desktop/web UI on top of the existing **class-assistant engine** that:

- Lets me start/stop recording from PC audio
- Shows **live transcript** in Hebrew
- Shows AI **notes & explanations** in Hebrew (or Hebrew + English)
- Saves & loads sessions (so I can review later)
- Fully supports **RTL** and mixed Hebrew/English text

---

## 2. High-level Architecture

### Option A – Local web app (recommended)

- **Backend**: existing Python scripts + a small HTTP API (FastAPI/Flask)
- **Frontend**: React (Vite / Next) running in browser on `http://localhost:3000`
- Communication:
  - UI → Python:
    - `POST /session/start`
    - `POST /session/stop`
    - `GET /session/:id/status`
    - `GET /session/:id/transcript`
    - `GET /session/:id/notes`
  - Python keeps doing:
    - record → Whisper → Ollama
    - store chunks in local JSON/SQLite/files

### Option B – Electron app

Same as A, but UI + backend packaged as a desktop app.  
Good if you want a single `.exe`, but more work at the start.

---

## 3. Data model (MVP)

**Session**

```ts
type Session = {
  id: string;               // UUID or timestamp
  title: string;            // "Discrete Math - 2025-03-10"
  createdAt: string;
  status: "recording" | "stopped";
  language: "he";
  chunks: TranscriptChunk[];
};
TranscriptChunk

ts
Copy code
type TranscriptChunk = {
  index: number;
  timestampStart: string;   // "2025-03-10T18:30:00"
  timestampEnd: string;
  transcript: string;       // Hebrew text from Whisper
  notes: string;            // Markdown/HTML from Ollama
};
4. UI Pages / Screens
4.1 Home / Session list
Purpose: pick old sessions or start a new one.

Elements

Button: Start new session

List of previous sessions:

Title (Hebrew allowed)

Date & time

Status (Recording / Finished)

Action buttons:

Open

Delete (optional)

4.2 Recording screen
Core screen for live class.

Layout idea

Two-column layout:

Left column – Transcript (live)

Right column – Notes & explanations

txt
Copy code
+-------------------------------------------------------------+
| [Back]  Session title: דוגמה - מבוא למתמטיקה דיסקרטית      |
|                                                             |
| [Start Recording] [Stop Recording] [Save & Exit]            |
| [Input device dropdown]                                     |
+---------------------------+---------------------------------+
|        Transcript         |            Notes                |
|   (RTL text area)         |      (RTL markdown viewer)      |
|                           |                                 |
|  ■ Scrollable list of     |  ■ For each chunk:              |
|    chunks:                |     - סיכום                     |
|   [18:30] ...             |     - הסברים                    |
|   [18:31] ...             |     - שאלות תרגול              |
+---------------------------+---------------------------------+
Controls

Start Recording:

Calls backend POST /session/start.

Stop Recording:

Calls backend POST /session/stop.

Input device dropdown:

Populated from GET /devices (Python returns WASAPI devices).

Live update:

UI polls every X seconds or uses WebSocket to fetch new chunks.

4.3 Session review screen
After class, or for past lessons.

Features

Filter / search in transcript (Hebrew text search).

Collapse/expand each chunk’s notes.

“Export to Markdown/PDF” button.

5. API Contract (backend you’ll add around the Python engine)
Minimal example with FastAPI (pseudo-contract):

http
Copy code
GET /devices
→ [
  { "id": 0, "name": "Speakers (Realtek...)"},
  { "id": 3, "name": "Headphones (USB Audio)"},
]

POST /session
Body: { "title": "שם השיעור", "language": "he", "deviceId": 0 }
→ { "id": "session-123", "status": "recording" }

POST /session/{id}/stop
→ { "id": "session-123", "status": "stopped" }

GET /session
→ [SessionSummary...]

GET /session/{id}
→ Full Session object

GET /session/{id}/chunks
→ [TranscriptChunk...]

GET /session/{id}/stream (optional, WebSocket)
→ pushes new chunks as they arrive
The existing Python logic (record -> transcribe -> ask_ollama) becomes a worker that is bound to a session.

6. React UI structure (example)
tsx
Copy code
// src/App.tsx
<Route path="/" element={<SessionListPage />} />
<Route path="/session/:id" element={<SessionPage />} />

// src/pages/SessionListPage.tsx
// - fetches sessions from /session
// - renders "new session" form

// src/pages/SessionPage.tsx
// - shows controls, transcript, notes
// - starts/stops recording
// - polls /session/:id/chunks

// src/components/TranscriptPanel.tsx
// - props: chunks[]
// - shows list of transcript texts (Hebrew, RTL)

// src/components/NotesPanel.tsx
// - props: chunks[]
// - renders notes as markdown (react-markdown)
// - RTL support
7. Hebrew & RTL Support
This is important if you want it to feel natural.

7.1 Base HTML direction
In your root HTML or main React container:

html
Copy code
<html lang="he" dir="rtl">
or in React:

tsx
Copy code
return (
  <div dir="rtl" style={{ fontFamily: "Alef, Arial, sans-serif" }}>
    {/* app */}
  </div>
);
7.2 Mixed Hebrew + English
Use CSS:

css
Copy code
.rtl {
  direction: rtl;
  unicode-bidi: bidi-override;
}
Wrap Hebrew-heavy blocks:

tsx
Copy code
<p className="rtl">{chunk.transcript}</p>
For code snippets or English-only text, use dir="ltr":

tsx
Copy code
<pre dir="ltr">
  {code}
</pre>
7.3 Fonts
Use a font that supports Hebrew nicely:

Google Fonts: Alef, Rubik, Assistant, Heebo

Example import:

css
Copy code
@import url('https://fonts.googleapis.com/css2?family=Heebo:wght@300;400;500;700&display=swap');

body {
  font-family: 'Heebo', system-ui, sans-serif;
}
8. UX details specific to Hebrew
Line height: slightly larger for readability (e.g. line-height: 1.6).

Chunk labels: timestamps should stay LTR, but chunk content RTL:

tsx
Copy code
<div className="chunk">
  <span dir="ltr" className="time">[18:30]</span>
  <span className="rtl text">{chunk.transcript}</span>
</div>
Search: support searching with/without niqqud (usually users type without).

Copy/paste: use plain text areas so copying Hebrew into WhatsApp/Docs just works.

9. Future features (nice extras)
🔁 Playback: record and store the raw audio, allow replay of specific chunks.

🌐 Dual-language mode: Hebrew transcript, English explanation.

🧠 “Quiz me” mode:

Button that sends all notes to the model with prompt:
“Ask me 5 questions about this lesson.”

🗂️ Tags per session: “Discrete Math”, “CS”, “History”.

☁️ Sync: store sessions in a local DB now, add cloud sync later (Supabase/Firebase).

10. Implementation order (roadmap)
Week 1 – Backend shell

Wrap current Python engine with FastAPI.

Implement /session, /session/{id}, /session/{id}/chunks.

Keep current file-writing logic, just return chunks via API.

Week 2 – Basic React UI

Session list + Session page.

“Start Recording” / “Stop Recording” buttons.

Poll chunks every 5s and render transcript + notes.

Week 3 – Hebrew polish

RTL layout, fonts, styling.

Better chunk design, scrolling, and timestamps.

Week 4 – Extras

Device selector.

Export to Markdown/PDF.

Quiz / practice questions per session.

11. Summary
The UI is basically:

A sessions manager on top

A live transcript + notes viewer for each session

A thin API around your existing Python engine

Everything is designed from the start to support Hebrew, RTL, and mixed HE/EN content, so when you decide to build the React/Electron UI, you already have a clear spec to follow.

makefile
Copy code
::contentReference[oaicite:0]{index=0}