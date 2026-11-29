"""Render a storyshorts timeline with local Chromium and FFmpeg."""
import argparse
import json
from pathlib import Path
import subprocess
from uuid import uuid4

from jsonschema import Draft202012Validator
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SCHEMA = json.loads((HERE.parent / "schema" / "story.json").read_text(encoding="utf-8"))


def render(spec, output):
    story = json.loads(spec.read_text(encoding="utf-8"))
    Draft202012Validator(SCHEMA).validate(story)
    previous = 0
    for scene in story["scenes"]:
        if abs(scene["start"] - previous) > 1e-6 or scene["end"] <= previous:
            raise ValueError("Scenes must cover the timeline in chronological order without gaps.")
        previous = scene["end"]
    if abs(previous - story["duration"]) > 1e-6:
        raise ValueError("The last scene must end at duration.")
    for key in ("subs", "hud", "cards"):
        for event in story[key]:
            end = event.get("end", event["at"] + event["dur"] if "dur" in event else story["duration"])
            if not event["at"] < end <= story["duration"]:
                raise ValueError(f"{key} event falls outside the story duration.")
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(f".{output.stem}-{uuid4().hex}.mp4")
    fps = story["fps"]
    audio = []
    if "audio" in story:
        audio_file = (spec.parent / story["audio"]).resolve(strict=True)
        audio = ["-i", str(audio_file), "-map", "0:v:0", "-map", "1:a:0",
                 "-af", "apad", "-shortest", "-c:a", "aac"]
    command = ["ffmpeg", "-v", "error", "-n", "-f", "image2pipe", "-framerate", str(fps),
               "-i", "-", *audio, "-c:v", "libx264", "-preset", "fast", "-crf", "18",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(temporary)]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto((HERE / "stage.html").as_uri())
        page.evaluate("(story) => { window.__init(story); return window.__ready; }", story)
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            try:
                for frame in range(round(story["duration"] * fps)):
                    page.evaluate("(t) => window.__seek(t)", frame / fps)
                    if errors:
                        raise RuntimeError(errors[0])
                    encoder.stdin.write(page.screenshot(type="jpeg", quality=94))
            finally:
                encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("FFmpeg could not encode the story.")
    temporary.rename(output)
    print(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--batch", action="store_true", help="Render every JSON spec in the input folder.")
    args = parser.parse_args()
    if args.batch:
        specs = sorted(args.spec.glob("*.json"))
        if not specs:
            parser.error("The input directory has no JSON specs.")
        for spec in specs:
            render(spec, args.output / (spec.stem + ".mp4"))
    else:
        render(args.spec, args.output)


if __name__ == "__main__":
    main()
