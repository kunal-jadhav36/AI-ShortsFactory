import os
import glob
import subprocess

ROOT = r"D:\ShortsFactory"
VIDEO_DIR = os.path.join(ROOT, "Videos")

videos = [
    f for f in glob.glob(os.path.join(VIDEO_DIR, "AI_Short_*.mp4"))
    if not f.endswith("_subtitled.mp4")
]

if not videos:
    raise FileNotFoundError("No original video found")

video = max(videos, key=os.path.getmtime)
name = os.path.splitext(os.path.basename(video))[0]

srt = name + ".srt"
srt_path = os.path.join(VIDEO_DIR, srt)

if not os.path.exists(srt_path):
    raise FileNotFoundError("Matching SRT not found: " + srt_path)

output = name + "_subtitled.mp4"

subprocess.run([
    "ffmpeg", "-y",
    "-i", os.path.basename(video),
    "-vf", f"subtitles=filename='{srt}':force_style='FontName=Arial,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=3,Shadow=1,Alignment=2,MarginV=150'",
    "-c:v", "libx264",
    "-preset", "ultrafast",
    "-c:a", "copy",
    output
], cwd=VIDEO_DIR, check=True)

print("SUCCESS:", os.path.join(VIDEO_DIR, output))
