import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import generate_process
import main


class ReelTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.uploads = Path(workspace.name) / "uploads"
        self.reels = Path(workspace.name) / "reels"
        self.reels.mkdir()
        for module in (main, generate_process):
            paths = patch.multiple(module, UPLOAD_FOLDER=self.uploads, REELS_FOLDER=self.reels)
            paths.start()
            self.addCleanup(paths.stop)
        self.addCleanup(setattr, main.app, "static_folder", main.app.static_folder)
        main.app.static_folder = str(self.reels.parent)
        self.client = main.app.test_client()

    def test_pages_and_bad_upload(self):
        for route in ("/", "/create", "/gallery"):
            self.assertEqual(self.client.get(route).status_code, 200)
        response = self.client.post("/create", data={
            "text": "Hello", "file1": (io.BytesIO(b"invalid"), "fake.png")
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(list(self.uploads.iterdir()), [])

    @unittest.skipUnless(
        all(shutil.which(binary) for binary in ("ffmpeg", "ffprobe", "espeak-ng")),
        "FFmpeg and eSpeak NG required",
    )
    def test_upload_worker_and_gallery(self):
        def photo(image_format, size):
            stream = io.BytesIO()
            Image.new("RGB", size, "orange").save(stream, image_format)
            stream.seek(0)
            return stream

        response = self.client.post("/create", data={
            "text": "Hello",
            "file1": (photo("JPEG", (120, 80)), "same name.jpg"),
            "file2": (photo("WEBP", (80, 120)), "same name.jpg"),
            "file3": (photo("PNG", (80, 80)), "third.png"),
        })
        self.assertEqual(response.status_code, 303)
        self.assertIn(b"Your reel is queued", self.client.get(response.location).data)
        with patch.dict(os.environ, {"ELEVENLABS_API_KEY": ""}):
            generate_process.process_jobs()
        output, = self.reels.glob("*.mp4")
        streams = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height",
            "-of", "csv=p=0", str(output)
        ], text=True)
        self.assertIn("h264,1080,1920", streams)
        self.assertIn("aac", streams)
        duration = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(output)
        ], text=True)
        self.assertAlmostEqual(float(duration), 3, delta=0.15)
        self.assertIn(output.name.encode(), self.client.get(response.location).data)
        with self.client.get(f"/static/reels/{output.name}") as download:
            self.assertEqual(download.status_code, 200)
            self.assertEqual(download.mimetype, "video/mp4")
            self.assertEqual(download.data, output.read_bytes())
