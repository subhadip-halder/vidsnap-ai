from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from flask import Flask, redirect, render_template, request, url_for
from PIL import Image, ImageOps, UnidentifiedImageError

ROOT = Path(__file__).resolve().parent
UPLOAD_FOLDER = ROOT / "user_uploads"
REELS_FOLDER = ROOT / "static" / "reels"
IMAGE_FORMATS = ("JPEG", "PNG", "WEBP")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/create", methods=["GET", "POST"])
def create():
    if request.method == "GET":
        return render_template("create.html")

    narration = request.form.get("text", "").strip()
    files = [file for file in request.files.values() if file.filename]
    if not 1 <= len(files) <= 20 or not 1 <= len(narration) <= 2000:
        return render_template(
            "create.html",
            error="Add 1–20 images and enter up to 2,000 characters of narration.",
        ), 400

    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=UPLOAD_FOLDER) as staging:
        job = Path(staging) / uuid4().hex
        job.mkdir()
        try:
            for index, file in enumerate(files):
                with Image.open(file.stream, formats=IMAGE_FORMATS) as image:
                    if image.width * image.height > 25_000_000:
                        raise ValueError("Image exceeds the pixel limit")
                    image = ImageOps.exif_transpose(image).convert("RGB")
                    image = ImageOps.pad(image, (1080, 1920), color="black")
                    image.save(job / f"frame-{index:03}.png")
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
            return render_template(
                "create.html",
                error="Use valid JPEG, PNG or WebP images up to 25 megapixels each.",
            ), 400
        (job / "desc.txt").write_text(narration, encoding="utf-8")
        job.rename(UPLOAD_FOLDER / job.name)

    return redirect(url_for("gallery", queued=job.name), code=303)


@app.errorhandler(413)
def upload_too_large(_error):
    return render_template("create.html", error="Uploads must be under 32 MB total."), 413


@app.route("/gallery")
def gallery():
    reels = sorted(
        (path for path in REELS_FOLDER.glob("*.mp4") if path.is_file()),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    queued = request.args.get("queued")
    queued = queued if queued and len(queued) == 32 and all(
        char in "0123456789abcdef" for char in queued
    ) else None
    job = UPLOAD_FOLDER / queued if queued else None
    failed = job is not None and (job / "failed.txt").is_file()
    return render_template(
        "gallery.html",
        reels=[path.name for path in reels],
        failed=failed,
        pending=job is not None and job.is_dir() and not failed
        and all(path.stem != queued for path in reels),
    )


if __name__ == "__main__":
    app.run()
