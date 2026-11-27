
import json
import traceback
from pathlib import Path
from datetime import datetime

from optimum.intel import OVStableDiffusionPipeline
from PIL import Image, ImageOps


# ==========================================
# PROJECT PATHS
# ==========================================

BASE_DIR = Path(r"D:\ShortsFactory")

PROMPT_DIR = BASE_DIR / "ImageGeneration" / "Prompts"

MODEL_DIR = (
    BASE_DIR
    / "ImageGeneration"
    / "Models"
    / "SD15_OpenVINO"
)

OUTPUT_BASE = BASE_DIR / "Visuals"

PROGRESS_FILE = (
    BASE_DIR
    / "ImageGeneration"
    / "image_progress.json"
)


# ==========================================
# IMAGE SETTINGS
# ==========================================

DEVICE = "GPU"

IMAGE_WIDTH = 512
IMAGE_HEIGHT = 896

OUTPUT_WIDTH = 1080
OUTPUT_HEIGHT = 1920

INFERENCE_STEPS = 20


# ==========================================
# PROGRESS TRACKING
# ==========================================

def update_progress(
    status,
    total=0,
    completed=0,
    current=0,
    message=""
):

    progress = {
        "stage": "image_generation",
        "status": status,
        "total": total,
        "completed": completed,
        "remaining": max(0, total - completed),
        "current_image": current,
        "percentage": round(
            completed / total * 100, 1
        ) if total else 0,
        "message": message,
        "updated_at": datetime.now().isoformat()
    }

    PROGRESS_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_file = PROGRESS_FILE.with_suffix(".tmp")

    temp_file.write_text(
        json.dumps(progress, indent=2),
        encoding="utf-8"
    )

    temp_file.replace(PROGRESS_FILE)

    print(
        f"PROGRESS: {completed}/{total} | "
        f"{progress['percentage']}% | "
        f"{progress['remaining']} remaining | "
        f"{message}",
        flush=True
    )


# ==========================================
# MAIN IMAGE GENERATION
# ==========================================

def main():

    total = 0
    completed = 0

    try:

        # STEP 1: FIND LATEST VISUAL PROMPTS

        files = list(
            PROMPT_DIR.glob("*_visuals.json")
        )

        if not files:
            raise FileNotFoundError(
                "No visual prompts JSON found"
            )

        json_file = max(
            files,
            key=lambda p: p.stat().st_mtime
        )

        print(
            f"Using prompts: {json_file}",
            flush=True
        )

        # STEP 2: READ PROMPTS

        with open(
            json_file,
            "r",
            encoding="utf-8"
        ) as f:

            data = json.load(f)

        prompts = data.get("prompts", [])

        if not prompts:
            raise ValueError(
                "No visual prompts found"
            )

        total = len(prompts)

        print(
            f"Total images to generate: {total}",
            flush=True
        )

        # STEP 3: CREATE OUTPUT DIRECTORY

        OUTPUT_BASE.mkdir(
            parents=True,
            exist_ok=True
        )

        output_dir = OUTPUT_BASE / datetime.now().strftime(
            "AI_Visuals_%Y%m%d_%H%M%S"
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        # STEP 4: LOAD MODEL ON CPU

        update_progress(
            "loading",
            total,
            0,
            0,
            "Loading Stable Diffusion OpenVINO model on CPU"
        )

        print(
            "Loading Stable Diffusion OpenVINO model on CPU...",
            flush=True
        )

        pipe = OVStableDiffusionPipeline.from_pretrained(
            str(MODEL_DIR),
            device=DEVICE,
            compile=False
        )

        pipe.reshape(
            1,
            IMAGE_HEIGHT,
            IMAGE_WIDTH,
            1
        )

        pipe.compile()

        print(
            "Model loaded successfully on CPU.",
            flush=True
        )

        # STEP 5: GENERATE IMAGES

        for index, prompt in enumerate(
            prompts,
            start=1
        ):

            update_progress(
                "generating",
                total,
                completed,
                index,
                f"Generating image {index}/{total}"
            )

            print(
                f"Generating image {index}/{total}",
                flush=True
            )

            image = pipe(
                prompt=str(prompt),
                height=IMAGE_HEIGHT,
                width=IMAGE_WIDTH,
                num_inference_steps=INFERENCE_STEPS
            ).images[0]

            # RESIZE TO YOUTUBE SHORTS RESOLUTION

            image = ImageOps.fit(
                image,
                (OUTPUT_WIDTH, OUTPUT_HEIGHT),
                method=Image.Resampling.LANCZOS
            )

            output_file = (
                output_dir
                / f"scene_{index:02d}.png"
            )

            image.save(output_file)

            completed = index

            update_progress(
                "generating",
                total,
                completed,
                index,
                f"Image {index}/{total} completed"
            )

            print(
                f"Saved: {output_file}",
                flush=True
            )

        # STEP 6: COMPLETED

        update_progress(
            "completed",
            total,
            total,
            total,
            "All images generated successfully"
        )

        print(
            "ALL IMAGES GENERATED SUCCESSFULLY",
            flush=True
        )

        print(
            f"Total images: {total}",
            flush=True
        )

        print(
            f"Output folder: {output_dir}",
            flush=True
        )

    except Exception as error:

        update_progress(
            "failed",
            total,
            completed,
            completed,
            str(error)
        )

        traceback.print_exc()

        raise


if __name__ == "__main__":
    main()
