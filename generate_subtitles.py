import os
import glob
import whisper

ROOT = r"D:\ShortsFactory"
VIDEO_DIR = os.path.join(ROOT, "Videos")
AUDIO_DIR = os.path.join(ROOT, "Audio")
MODEL_DIR = os.path.join(ROOT, "AI_Models", "Whisper")

os.makedirs(MODEL_DIR, exist_ok=True)

videos = glob.glob(os.path.join(VIDEO_DIR, "AI_Short_*.mp4"))
if not videos:
    raise FileNotFoundError("No generated video found")

video = max(videos, key=os.path.getmtime)
name = os.path.splitext(os.path.basename(video))[0]
audio = os.path.join(AUDIO_DIR, name + ".wav")

if not os.path.exists(audio):
    raise FileNotFoundError("Matching audio not found")

print("Loading Whisper model...")
model = whisper.load_model("base", download_root=MODEL_DIR)

print("Transcribing audio...")
result = model.transcribe(audio)

def timestamp(seconds):
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

srt_path = os.path.join(VIDEO_DIR, name + ".srt")

with open(srt_path, "w", encoding="utf-8") as f:
    for i, segment in enumerate(result["segments"], 1):
        f.write(f"{i}\n")
        f.write(f"{timestamp(segment['start'])} --> {timestamp(segment['end'])}\n")
        f.write(segment["text"].strip() + "\n\n")

print("SUCCESS:", srt_path)
