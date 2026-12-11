import logging
import math
import os
import shutil
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from main import REELS_FOLDER, UPLOAD_FOLDER
from text_to_audio import text_to_speech_file

LOGGER = logging.getLogger(__name__)


def render_reel(frames, audio, output):
    duration = float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
        text=True, timeout=30,
    ))
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Narration must have a positive duration")

    seconds_per_image = max(1.0, math.ceil(duration * 25 / len(frames)) / 25)
    manifest = audio.parent / "frames.ffconcat"
    lines = ["ffconcat version 1.0"]
    for frame in frames:
        lines.extend((f"file '{frame.name}'", f"duration {seconds_per_image:.2f}"))
    lines.append(f"file '{frames[-1].name}'")
    manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
         "-f", "concat", "-safe", "1", "-i", str(manifest), "-i", str(audio),
         "-map", "0:v:0", "-map", "1:a:0", "-r", "30", "-c:v", "libx264",
         "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-af", "apad", "-t", f"{seconds_per_image * len(frames):.2f}",
         "-movflags", "+faststart", str(output)],
        check=True, timeout=300,
    )


def process_jobs():
    for job in sorted(UPLOAD_FOLDER.iterdir()):
        if not job.is_dir() or len(job.name) != 32:
            continue
        frames = sorted(job.glob("frame-*.png"))
        output = REELS_FOLDER / f"{job.name}.mp4"
        failure = job / "failed.txt"
        if not frames or output.exists() or failure.exists():
            continue
        try:
            with TemporaryDirectory(dir=REELS_FOLDER) as work:
                work = Path(work)
                for frame in frames:
                    os.link(frame, work / frame.name)
                narration = (job / "desc.txt").read_text(encoding="utf-8")
                audio = text_to_speech_file(narration, work)
                temporary_output = work / "reel.mp4"
                render_reel(sorted(work.glob("frame-*.png")), audio, temporary_output)
                temporary_output.replace(output)
            LOGGER.info("Created reel %s", job.name)
        except Exception as error:
            status = getattr(error, "status_code", None)
            if status:
                LOGGER.error("Reel %s failed with HTTP %s", job.name, status)
            else:
                LOGGER.error("Reel %s failed (%s)", job.name, type(error).__name__)
            failure.write_text(type(error).__name__ + "\n", encoding="utf-8")


def main():
    if not all(shutil.which(binary) for binary in ("ffmpeg", "ffprobe")):
        raise SystemExit("Install FFmpeg and ensure ffmpeg and ffprobe are on PATH.")

    use_elevenlabs = bool(os.environ.get("ELEVENLABS_API_KEY", "").strip())
    if not use_elevenlabs and not shutil.which("espeak-ng"):
        raise SystemExit("Install eSpeak NG for offline narration or set ELEVENLABS_API_KEY.")

    logging.basicConfig(level=logging.INFO)
    LOGGER.info("Using %s narration", "ElevenLabs" if use_elevenlabs else "offline eSpeak NG")
    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    REELS_FOLDER.mkdir(parents=True, exist_ok=True)
    while True:
        process_jobs()
        time.sleep(4)


if __name__ == "__main__":
    main()
