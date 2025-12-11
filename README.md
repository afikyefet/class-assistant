# Class Assistant

A web application for recording, transcribing, and generating AI-powered notes from Hebrew class sessions.

## Features

- 🎤 Record audio from PC (system audio loopback or input devices)
- 📝 Real-time Hebrew transcription using Whisper
- 🤖 AI-generated notes and explanations using Ollama
- 💾 Session management (save and review past sessions)
- 🌐 Full RTL (Right-to-Left) Hebrew support
- 🎨 Modern, responsive UI

## Architecture

- **Backend**: FastAPI (Python) - handles recording, transcription, and AI processing
- **Frontend**: React + TypeScript + Vite - web UI with RTL support
- **Storage**: JSON files (sessions stored in `backend/sessions/`)

## Setup

### Prerequisites

- Python 3.8+
- Node.js 18+
- Ollama installed and running (for AI notes)
- Whisper model will be downloaded automatically on first run

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Make sure Ollama is running:
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# If not, start Ollama (depends on your installation)
```

5. Start the backend server:
```bash
python main.py
```

The API will be available at `http://localhost:8000`

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`

## Usage

1. Start both the backend and frontend servers
2. Open `http://localhost:3000` in your browser
3. Click "שיעור חדש" (New Session) to create a new recording session
4. Enter a session title (e.g., "מתמטיקה דיסקרטית - 10/03/2025")
5. Select an audio device (WASAPI loopback for system audio, or input devices)
6. Click "התחל הקלטה" (Start Recording)
7. The app will:
   - Record 45-second audio chunks
   - Transcribe each chunk to Hebrew
   - Generate AI notes and explanations
   - Display everything in real-time
8. Click "עצור הקלטה" (Stop Recording) when done
9. Review your session later from the home page

## Audio Device Setup

### Windows (Recommended)
- Use WASAPI loopback to capture system audio (speakers/headphones output)
- The app will automatically detect and use the default output device for loopback
- This captures audio from YouTube, Zoom, or any application playing on your PC

### Alternative Options
- Use "Stereo Mix" or virtual audio cable if WASAPI loopback doesn't work
- Use regular input devices (microphones) for direct audio input

## Configuration

Edit `backend/recording_worker.py` to adjust:
- `CHUNK_SECONDS`: Recording chunk duration (default: 45 seconds)
- `WHISPER_MODEL`: Whisper model size (default: "small")
- `OLLAMA_MODEL`: Ollama model name (default: "llama3.2:3b")

## API Endpoints

- `GET /devices` - List available audio devices
- `POST /session` - Create a new session
- `GET /session` - List all sessions
- `GET /session/{id}` - Get session details
- `POST /session/{id}/start` - Start recording
- `POST /session/{id}/stop` - Stop recording
- `GET /session/{id}/chunks` - Get transcript chunks
- `DELETE /session/{id}` - Delete a session

## Project Structure

```
class-assistant/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── session_manager.py   # Session storage and management
│   ├── recording_worker.py  # Audio recording and processing
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── pages/          # React pages
│   │   ├── components/     # React components
│   │   └── api/            # API client
│   └── package.json        # Node dependencies
└── sessions/               # Stored sessions (created at runtime)
```

## Troubleshooting

### Backend Issues
- **Whisper model download slow**: First run downloads the model. Be patient.
- **Ollama connection error**: Make sure Ollama is running on `http://localhost:11434`
- **Audio device not found**: Check that your audio devices are properly configured in Windows

### Frontend Issues
- **CORS errors**: Make sure the backend is running and CORS is configured correctly
- **API connection failed**: Check that the backend is on port 8000 and frontend proxy is configured

## License

MIT

