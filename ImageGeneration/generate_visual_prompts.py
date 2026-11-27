import json
import os
import sys
from pathlib import Path
import requests

SCRIPT_DIR = Path(r"D:\ShortsFactory\Scripts")
OUTPUT_DIR = Path(r"D:\ShortsFactory\ImageGeneration\Prompts")

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL = "qwen2.5:3b"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():

    # Read visual count from n8n argument or environment
    visual_count = int(
        sys.argv[1] if len(sys.argv) > 1
        else os.environ.get("VISUAL_COUNT", "10")
    )

    if visual_count < 1:
        raise ValueError("visualCount must be at least 1")

    scripts = list(SCRIPT_DIR.glob("AI_Short_*.txt"))

    if not scripts:
        raise FileNotFoundError("No narration file found")

    narration_file = max(
        scripts,
        key=lambda f: f.stat().st_mtime
    )

    narration = narration_file.read_text(
        encoding="utf-8-sig"
    ).strip()

    prompt = f"""
Create exactly {visual_count} chronological cinematic image prompts
based on this narration:

{narration}

Rules:
- Only non-human subjects.
- Absolutely no people, faces, hands, body parts or silhouettes.
- Use topic-related objects, machines, vehicles, animals,
  buildings, landscapes and environments.
- Every image must have a different composition.
- Photorealistic cinematic photography.
- No text, logos or watermarks.
- Return only valid JSON in this format:
{{"prompts": ["prompt 1", "prompt 2"]}}
"""

    print(
        f"Generating {visual_count} visual prompts...",
        flush=True
    )

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json"
        },
        timeout=300
    )

    response.raise_for_status()

    data = json.loads(
        response.json()["response"]
    )

    prompts = data.get("prompts", [])

    if len(prompts) < visual_count:
        raise ValueError(
            f"Expected {visual_count} prompts, "
            f"but received {len(prompts)}"
        )

    prompts = prompts[:visual_count]

    output_file = OUTPUT_DIR / (
        f"{narration_file.stem}_visuals.json"
    )

    output_file.write_text(
        json.dumps(
            {"prompts": prompts},
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print(
        f"SUCCESS: {len(prompts)} visual prompts generated",
        flush=True
    )

    print(f"Saved: {output_file}", flush=True)


if __name__ == "__main__":
    main()