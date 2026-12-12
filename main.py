
import asyncio
import json
import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Dict, List, Literal

import edge_tts
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Sheru AI Video Studio")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/outputs", StaticFiles(directory=str(OUTPUT_DIR)), name="outputs")

HTML_PAGE = """<!DOCTYPE html>
<html lang="hi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Sheru AI Video Studio</title>
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=Noto+Sans+Devanagari:wght@500;700&display=swap" rel="stylesheet" />
  <style>
    body { font-family: 'Inter', 'Noto Sans Devanagari', sans-serif; background: #070a12; color: #f8fafc; }
  </style>
</head>
<body class="min-h-screen flex flex-col">
  <header class="border-b border-slate-800 bg-slate-900/90 px-4 py-3">
    <div class="max-w-5xl mx-auto flex items-center justify-between">
      <div>
        <h1 class="text-lg font-bold text-white">Sheru AI Video Studio</h1>
        <p class="text-xs text-slate-400">Gemini Script + Veo 3D Video + Hindi Neural TTS + FFmpeg</p>
      </div>
      <select id="ratioSelect" class="rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-xs text-slate-200">
        <option value="9:16">9:16 Reels / Shorts</option>
        <option value="16:9">16:9 YouTube</option>
      </select>
    </div>
  </header>

  <main class="max-w-5xl w-full mx-auto px-4 py-6 flex flex-col gap-5">
    <section class="bg-slate-900 border border-slate-800 rounded-2xl p-4 flex flex-col gap-3">
      <label for="ideaInput" class="text-sm font-semibold text-amber-400">1. Apni Kahani ka Idea Likhein</label>
      <div class="flex flex-col sm:flex-row gap-2">
        <input id="ideaInput" type="text" class="flex-1 rounded-xl bg-slate-950 border border-slate-800 px-3.5 py-2.5 text-sm text-white focus:border-amber-500 focus:outline-none" value="Sheru Bhai white lion aur uska beta helicopter se duniya ka sabse mehenga gaming PC kharidne jaate hain" />
        <button id="genStoryBtn" type="button" class="px-4 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-sm cursor-pointer">
          Generate Storyboard
        </button>
      </div>
    </section>

    <section id="scenesWrap" class="flex flex-col gap-3"></section>

    <section class="bg-slate-900 border border-slate-800 rounded-2xl p-4 flex flex-col gap-3">
      <div class="flex items-center justify-between flex-wrap gap-2">
        <label class="inline-flex items-center gap-2 text-xs text-slate-300">
          <input id="subCheckbox" type="checkbox" checked class="accent-amber-500" />
          <span>Burn Hindi Subtitles into Video</span>
        </label>
        <button id="renderVideoBtn" type="button" class="px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-slate-950 font-bold text-sm cursor-pointer">
          Create Full AI Video (.mp4)
        </button>
      </div>

      <div id="progressBox" class="hidden bg-slate-950 border border-slate-800 rounded-xl p-3">
        <div class="flex justify-between text-xs text-slate-300 mb-1.5">
          <span id="statusText">Starting...</span>
          <span id="pctText">0%</span>
        </div>
        <div class="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
          <div id="pctBar" class="h-full bg-amber-500 transition-all" style="width: 0%"></div>
        </div>
      </div>

      <div id="resultBox" class="hidden flex flex-col gap-3 pt-2">
        <video id="resultVideo" controls class="w-full max-h-[480px] rounded-xl bg-black"></video>
        <a id="downloadLink" href="#" download="sheru-ai-reel.mp4" class="self-start px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-bold text-sm">Download MP4</a>
      </div>
    </section>
  </main>

  <script>
    let scenes = [];
    const ideaInput = document.getElementById("ideaInput");
    const ratioSelect = document.getElementById("ratioSelect");
    const scenesWrap = document.getElementById("scenesWrap");
    const genStoryBtn = document.getElementById("genStoryBtn");
    const renderVideoBtn = document.getElementById("renderVideoBtn");
    const subCheckbox = document.getElementById("subCheckbox");
    const progressBox = document.getElementById("progressBox");
    const statusText = document.getElementById("statusText");
    const pctText = document.getElementById("pctText");
    const pctBar = document.getElementById("pctBar");
    const resultBox = document.getElementById("resultBox");
    const resultVideo = document.getElementById("resultVideo");
    const downloadLink = document.getElementById("downloadLink");

    function renderScenes() {
      scenesWrap.innerHTML = "";
      scenes.forEach((sc, i) => {
        const div = document.createElement("div");
        div.className = "bg-slate-900 border border-slate-800 rounded-2xl p-4 flex flex-col gap-2.5";
        div.innerHTML = `
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-bold text-amber-400">Scene ${i + 1} — ${sc.character} (${sc.voice_gender})</span>
            <span class="text-xs text-slate-400">${sc.overlay || ""}</span>
          </div>
          <textarea rows="2" class="dlg w-full rounded-xl bg-slate-950 border border-slate-800 p-2.5 text-sm text-white">${sc.dialogue}</textarea>
          <textarea rows="2" class="prm w-full rounded-xl bg-slate-950 border border-slate-800 p-2.5 text-xs text-sky-300">${sc.video_prompt}</textarea>
        `;
        div.querySelector(".dlg").addEventListener("input", e => { sc.dialogue = e.target.value; });
        div.querySelector(".prm").addEventListener("input", e => { sc.video_prompt = e.target.value; });
        scenesWrap.appendChild(div);
      });
    }

    genStoryBtn.addEventListener("click", async () => {
      genStoryBtn.disabled = true;
      genStoryBtn.textContent = "Generating...";
      try {
        const res = await fetch("/api/generate-storyboard", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            idea: ideaInput.value,
            num_scenes: 4,
            aspect_ratio: ratioSelect.value
          })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed");
        scenes = data.scenes || [];
        renderScenes();
      } catch (err) {
        statusText.textContent = "Error: " + err.message;
        progressBox.classList.remove("hidden");
      } finally {
        genStoryBtn.disabled = false;
        genStoryBtn.textContent = "Generate Storyboard";
      }
    });

    renderVideoBtn.addEventListener("click", async () => {
      if (!scenes.length) return;
      renderVideoBtn.disabled = true;
      progressBox.classList.remove("hidden");
      resultBox.classList.add("hidden");

      try {
        const res = await fetch("/api/generate-video", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            scenes,
            aspect_ratio: ratioSelect.value,
            burn_subtitles: subCheckbox.checked
          })
        });
        const { job_id } = await res.json();

        const poll = setInterval(async () => {
          const r = await fetch(`/api/jobs/${job_id}`);
          const job = await r.json();
          statusText.textContent = job.status;
          pctText.textContent = `${job.progress}%`;
          pctBar.style.width = `${job.progress}%`;

          if (job.video_url) {
            clearInterval(poll);
            resultVideo.src = job.video_url;
            downloadLink.href = job.video_url;
            resultBox.classList.remove("hidden");
            renderVideoBtn.disabled = false;
          } else if (job.error) {
            clearInterval(poll);
            statusText.textContent = "Error: " + job.error;
            renderVideoBtn.disabled = false;
          }
        }, 2500);
      } catch (err) {
        statusText.textContent = "Error: " + err.message;
        renderVideoBtn.disabled = false;
      }
    });
  </script>
</body>
</html>"""


class SceneInput(BaseModel):
    character: str = "Sheru Bhai"
    voice_gender: Literal["male", "female", "kid"] = "male"
    dialogue: str
    video_prompt: str
    overlay: str = ""


class StoryboardRequest(BaseModel):
    idea: str
    num_scenes: int = Field(default=4, ge=2, le=8)
    aspect_ratio: Literal["9:16", "16:9"] = "9:16"


class VideoJobRequest(BaseModel):
    scenes: List[SceneInput]
    aspect_ratio: Literal["9:16", "16:9"] = "9:16"
    burn_subtitles: bool = True


JOBS: Dict[str, dict] = {}


def get_gemini_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in environment variables.")
    return genai.Client(api_key=api_key)


@app.get("/")
async def index():
    return HTMLResponse(content=HTML_PAGE)


@app.post("/api/generate-storyboard")
async def generate_storyboard(req: StoryboardRequest):
    try:
        client = get_gemini_client()
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))

    system_prompt = (
        "You are a viral Hindi YouTube Shorts / Instagram Reels scriptwriter. "
        "Create a multi-scene 3D animated anthropomorphic animal story (like 'Sheru Bhai' white lion in a suit) "
        f"in {req.num_scenes} scenes for aspect ratio {req.aspect_ratio}. "
        "Return ONLY valid JSON as an array of objects with keys: "
        "character, voice_gender ('male'|'female'|'kid'), dialogue (punchy Hindi Devanagari), "
        "video_prompt (detailed 3D Pixar-style cinematic prompt in English describing the character, outfit, action, camera, lighting), "
        "overlay (short badge like 'BREAKING NEWS', 'AURA 999+', 'PART 2 COMING SOON', or empty string)."
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=f"Story idea: {req.idea}",
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
        ),
    )

    try:
        scenes = json.loads(response.text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse storyboard JSON: {exc}")

    return {"scenes": scenes}


def pick_edge_voice(gender: str) -> str:
    if gender == "female":
        return "hi-IN-SwaraNeural"
    return "hi-IN-MadhurNeural"


async def synthesize_hindi_audio(text: str, gender: str, out_mp3: Path) -> None:
    voice = pick_edge_voice(gender)
    rate = "+12%" if gender == "kid" else "+0%"
    pitch = "+18Hz" if gender == "kid" else "+0Hz"
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(str(out_mp3))


def get_audio_duration(audio_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return max(2.0, float(res.stdout.strip()))


def generate_veo_clip(client: genai.Client, prompt: str, aspect_ratio: str, out_mp4: Path) -> None:
    operation = client.models.generate_videos(
        model="veo-2.0-generate-001",
        prompt=prompt,
        config=types.GenerateVideosConfig(
            aspect_ratio=aspect_ratio,
            person_generation="allow_adult",
        ),
    )
    while not operation.done:
        time.sleep(8)
        operation = client.operations.get(operation)

    if not operation.response or not operation.response.generated_videos:
        raise RuntimeError("Veo returned no video for prompt: " + prompt[:80])

    generated_video = operation.response.generated_videos[0]
    client.files.download(file=generated_video.video)
    generated_video.video.save(str(out_mp4))


def write_srt(text: str, duration: float, srt_path: Path) -> None:
    end_sec = max(1.0, duration)
    hrs = int(end_sec // 3600)
    mins = int((end_sec % 3600) // 60)
    secs = int(end_sec % 60)
    ms = int((end_sec - int(end_sec)) * 1000)
    srt_content = f"1\n00:00:00,000 --> {hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}\n{text}\n"
    srt_path.write_text(srt_content, encoding="utf-8")


def process_video_job(job_id: str, req: VideoJobRequest) -> None:
    job_dir = OUTPUT_DIR / f"tmp_{job_id}"
    job_dir.mkdir(parents=True, exist_ok=True)
    final_mp4 = OUTPUT_DIR / f"{job_id}.mp4"

    try:
        client = get_gemini_client()
        target_w, target_h = (720, 1280) if req.aspect_ratio == "9:16" else (1280, 720)
        scene_files: List[Path] = []
        total = len(req.scenes)

        for idx, scene in enumerate(req.scenes):
            JOBS[job_id]["status"] = f"Scene {idx + 1}/{total}: Generating Hindi voiceover..."
            JOBS[job_id]["progress"] = int((idx / total) * 80) + 5

            audio_path = job_dir / f"voice_{idx}.mp3"
            asyncio.run(synthesize_hindi_audio(scene.dialogue, scene.voice_gender, audio_path))
            audio_dur = get_audio_duration(audio_path)

            JOBS[job_id]["status"] = f"Scene {idx + 1}/{total}: Generating 3D AI video clip (Veo)..."
            raw_vid = job_dir / f"raw_{idx}.mp4"
            generate_veo_clip(client, scene.video_prompt, req.aspect_ratio, raw_vid)

            JOBS[job_id]["status"] = f"Scene {idx + 1}/{total}: Rendering subtitles & audio..."
            muxed_vid = job_dir / f"scene_{idx}.mp4"

            vf_filters = [
                f"scale={target_w}:{target_h}:force_original_aspect_ratio=increase",
                f"crop={target_w}:{target_h}",
                "fps=30",
            ]
            if req.burn_subtitles and scene.dialogue.strip():
                srt_path = job_dir / f"sub_{idx}.srt"
                write_srt(scene.dialogue.strip(), audio_dur, srt_path)
                escaped_srt = str(srt_path).replace("\\", "/").replace(":", "\\:")
                vf_filters.append(
                    f"subtitles='{escaped_srt}':force_style='FontName=Noto Sans Devanagari,FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Alignment=2,MarginV=48'"
                )

            cmd = [
                "ffmpeg",
                "-y",
                "-stream_loop",
                "-1",
                "-i",
                str(raw_vid),
                "-i",
                str(audio_path),
                "-t",
                f"{audio_dur:.2f}",
                "-vf",
                ",".join(vf_filters),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-shortest",
                str(muxed_vid),
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            scene_files.append(muxed_vid)

        JOBS[job_id]["status"] = "Stitching final MP4 reel..."
        JOBS[job_id]["progress"] = 90

        concat_txt = job_dir / "concat.txt"
        concat_txt.write_text(
            "\n".join(f"file '{p.resolve()}'" for p in scene_files),
            encoding="utf-8",
        )

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_txt),
                "-c",
                "copy",
                str(final_mp4),
            ],
            check=True,
            capture_output=True,
        )

        JOBS[job_id]["status"] = "Completed"
        JOBS[job_id]["progress"] = 100
        JOBS[job_id]["video_url"] = f"/outputs/{job_id}.mp4"
    except Exception as exc:
        JOBS[job_id]["status"] = "Error"
        JOBS[job_id]["error"] = str(exc)
    finally:
        shutil.rmtree(job_dir, ignore_errors=True)


@app.post("/api/generate-video")
async def start_video_job(req: VideoJobRequest, background_tasks: BackgroundTasks):
    if not req.scenes:
        raise HTTPException(status_code=400, detail="At least one scene is required.")
    job_id = uuid.uuid4().hex[:12]
    JOBS[job_id] = {
        "job_id": job_id,
        "status": "Queued",
        "progress": 0,
        "video_url": None,
        "error": None,
    }
    background_tasks.add_task(process_video_job, job_id, req)
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}")
async def get_job_status(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    fonts-noto-core \
    fonts-noto-extra \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p outputs

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
