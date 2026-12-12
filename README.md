# Sheru AI Video Studio (Full-Stack App)

Generate viral **3D AI Story Reels & Shorts with Hindi Neural Voiceover** (like the Sheru Bhai style videos) from a single text idea.

## Tech Stack
- **Backend:** Python + FastAPI
- **Story & Prompts:** Google Gemini (`gemini-2.5-flash`)
- **AI Video Clips:** Google Veo (`veo-2.0-generate-001` via `google-genai`)
- **Hindi Voiceover:** `edge-tts` (Free Neural Hindi `hi-IN-MadhurNeural` & `hi-IN-SwaraNeural`) + optional **ElevenLabs**
- **Video Stitching & Subtitles:** FFmpeg
- **Frontend:** Responsive HTML + Tailwind CSS UI (`static/index.html`)

---

## 1. Local Setup (PC / Laptop)

1. **Install Python 3.10+** and **FFmpeg** (make sure `ffmpeg` is in your system PATH).
2. Clone this repo and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and add your API key:
   ```bash
   cp .env.example .env
   ```
   Inside `.env`:
   ```env
   GEMINI_API_KEY=your_google_gemini_api_key_here
   # Optional (leave blank to use free hi-IN neural voices via edge-tts)
   ELEVENLABS_API_KEY=
   ```
4. Run the app:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
5. Open `http://localhost:8000` in your browser.

---

## 2. Deploy from GitHub (Render / Railway / Cloud Run)

This repo includes a `Dockerfile` with **FFmpeg** pre-installed:
1. Push all files to a new GitHub repository.
2. Connect the repository on **Render**, **Railway**, or **Google Cloud Run** (choose **Docker** runtime).
3. Add `GEMINI_API_KEY` (and optionally `ELEVENLABS_API_KEY`) in Environment Variables.
4. Deploy — your live web app URL will be ready!
