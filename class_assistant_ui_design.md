# Class Assistant UI -- Design Draft (with Hebrew Support)

## 1. Goal

Build a simple desktop/web UI on top of the existing **class-assistant
engine** that:

-   Lets me start/stop recording from PC audio
-   Shows **live transcript** in Hebrew
-   Shows AI **notes & explanations** in Hebrew (or Hebrew + English)
-   Saves & loads sessions (so I can review later)
-   Fully supports **RTL** and mixed Hebrew/English text

------------------------------------------------------------------------

## 2. High-level Architecture

### Option A -- Local web app (recommended)

-   **Backend**: existing Python scripts + a small HTTP API
    (FastAPI/Flask)
-   **Frontend**: React (Vite / Next) running in browser on
    `http://localhost:3000`
-   Communication:
    -   UI → Python:
        -   `POST /session/start`
        -   `POST /session/stop`
        -   `GET /session/:id/status`
        -   `GET /session/:id/transcript`
        -   `GET /session/:id/notes`
    -   Python keeps doing:
        -   record → Whisper → Ollama
        -   store chunks in local JSON/SQLite/files

### Option B -- Electron app

Same as A, but UI + backend packaged as a desktop app.\
Good if you want a single `.exe`, but more work at the start.

------------------------------------------------------------------------

## 3. Data model (MVP)

**Session**

``` ts
type Session = {
  id: string;               // UUID or timestamp
  title: string;            // "Discrete Math - 2025-03-10"
  createdAt: string;
  status: "recording" | "stopped";
  language: "he";
  chunks: TranscriptChunk[];
};
```

**TranscriptChunk**

``` ts
type TranscriptChunk = {
  index: number;
  timestampStart: string;   // "2025-03-10T18:30:00"
  timestampEnd: string;
  transcript: string;       // Hebrew text from Whisper
  notes: string;            // Markdown/HTML from Ollama
};
```

------------------------------------------------------------------------

## 4. UI Pages / Screens

### 4.1 Home / Session list

-   **Purpose**: pick old sessions or start a new one.

**Elements**

-   Button: `Start new session`
-   List of previous sessions:
    -   Title (Hebrew allowed)
    -   Date & time
    -   Status (Recording / Finished)
-   Action buttons:
    -   `Open`
    -   `Delete` (optional)

------------------------------------------------------------------------

### 4.2 Recording screen

Core screen for live class.

**Layout idea**

Two-column layout:

  --------------------------- ---------------------------------
  Transcript RTL text \|      Notes RTL markdown viewer

  --------------------------- ---------------------------------

**Controls**

-   `Start Recording`
-   `Stop Recording`
-   `Input device dropdown`

------------------------------------------------------------------------

### 4.3 Session review screen

-   Filter/search transcript
-   Expand chunk notes
-   Export to MD/PDF

------------------------------------------------------------------------

## 5. API Contract

Minimal example:

    GET /devices
    POST /session
    POST /session/{id}/stop
    GET /session
    GET /session/{id}
    GET /session/{id}/chunks

------------------------------------------------------------------------

## 6. React UI Structure

    App.tsx
    SessionListPage.tsx
    SessionPage.tsx
    TranscriptPanel.tsx
    NotesPanel.tsx

------------------------------------------------------------------------

## 7. Hebrew & RTL Support

-   `dir="rtl"`
-   `unicode-bidi: bidi-override;`
-   Use Alef/Rubik/Heebo fonts
-   Wrap Hebrew text in RTL containers

------------------------------------------------------------------------

## 8. UX Hebrew Details

-   Larger line height\
-   Timestamp LTR, content RTL\
-   Plain-text for copy/paste compatibility

------------------------------------------------------------------------

## 9. Future Features

-   Audio playback
-   Dual-language explanations
-   "Quiz me" mode
-   Tags & cloud sync

------------------------------------------------------------------------

## 10. Implementation Roadmap

1.  Backend shell\
2.  Basic React UI\
3.  Hebrew polish\
4.  Extras

------------------------------------------------------------------------

## 11. Summary

A clean, RTL-friendly UI on top of your Python engine using React +
FastAPI, with live transcript, notes, session management, and
Hebrew-native UX.
