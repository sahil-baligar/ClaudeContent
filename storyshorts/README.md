# Storyshorts

A deterministic renderer for original vertical suspense shorts. Time scenes and subtitles in a JSON timeline and render a 1080 × 1920 MP4 using local Chromium and FFmpeg.

## Quick start

Install Python 3.10 or later and put FFmpeg on PATH. From this directory run:

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python engine/render.py stories/the-lighthouse-signal.json output/the-lighthouse-signal.mp4
python engine/render.py --batch stories output/batch
```

Watch [The lighthouse signal](examples/the-lighthouse-signal.mp4). Supply an optional local recording with the `audio` field as a path relative to the spec. Silent stories work out of the box. See [PLAYBOOK.md](PLAYBOOK.md) for writing and checking a short.
