import os
import glob
import subprocess

ROOT = r"D:\ShortsFactory"
VISUAL_DIR = os.path.join(ROOT, "Visuals")
AUDIO_DIR = os.path.join(ROOT, "Audio")
VIDEO_DIR = os.path.join(ROOT, "Videos")

images = glob.glob(os.path.join(VISUAL_DIR, "AI_Short_*.png"))

if not images:
    raise FileNotFoundError("No visual found")

image = max(images, key=os.path.getmtime)
name = os.path.splitext(os.path.basename(image))[0]

audio = os.path.join(AUDIO_DIR, name + ".wav")
output = os.path.join(VIDEO_DIR, name + ".mp4")

if not os.path.exists(audio):
    raise FileNotFoundError("Matching audio not found: " + audio)

os.makedirs(VIDEO_DIR, exist_ok=True)

duration = float(subprocess.check_output([
    "ffprobe", "-v", "error",
    "-show_entries", "format=duration",
    "-of", "default=noprint_wrappers=1:nokey=1",
    audio
], text=True).strip())

video_filter = (
    "zoompan="
    "z='min(zoom+0.0025,1.35)':"
    "x='(iw-iw/zoom)/2+50*sin(on/90)':"
    "y='(ih-ih/zoom)/2+35*cos(on/110)':"
    "d=1:s=1080x1920:fps=30,"
    "format=yuv420p"
)

subprocess.run([
    "ffmpeg", "-y",
    "-loop", "1",
    "-framerate", "30",
    "-i", image,
    "-i", audio,
    "-vf", video_filter,
    "-t", str(duration),
    "-c:v", "libx264",
    "-preset", "ultrafast",
    "-crf", "23",
    "-c:a", "aac",
    "-b:a", "128k",
    "-shortest",
    output
], check=True)

print("SUCCESS:", output)