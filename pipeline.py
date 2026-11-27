import os
import subprocess
import sys

ROOT = r"D:\ShortsFactory"

steps = [
    "generate_voice.py",
    "generate_visual.py",
    "create_video.py",
    "generate_subtitles.py",
    "burn_subtitles.py"
]

print("Starting YouTube Shorts Factory...")

for step in steps:
    path = os.path.join(ROOT, step)
    print(f"\nRunning: {step}")
    subprocess.run([sys.executable, path], cwd=ROOT, check=True)

print("\nALL STEPS COMPLETED SUCCESSFULLY!")
