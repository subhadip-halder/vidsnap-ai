# VidSnap AI

VidSnap AI turns photos and a short script into a narrated vertical video. Upload your photos, write the voiceover, and download a **1080 × 1920 MP4** from the gallery. Narration runs offline by default, so you can try the full workflow without an API key.

## Quick start

Use Python 3.11 or newer. Install FFmpeg with `ffprobe` and the `libx264` encoder, plus eSpeak NG for offline narration.

**macOS (Homebrew)**

```sh
brew install python ffmpeg espeak-ng
```

**Ubuntu**

```sh
sudo apt update
sudo apt install ffmpeg espeak-ng python3-venv
```

From the project directory, create a virtual environment and install the Python dependencies:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Start the **web app** in that terminal:

```sh
python main.py
```

Open a second terminal in the project directory and start the **background worker**:

```sh
source .venv/bin/activate
python generate_process.py
```

Keep both terminals running and open [VidSnap AI on localhost](http://127.0.0.1:5000/).

## Make your first reel

1. Open **Create Reel** and choose your first photo. Use **+ Add File** to add more photos in the order you want them to appear.
2. Enter your voiceover script. For a quick demo, try “Here are three of my favorite moments from this weekend.”
3. Click **Create Reel**. The gallery shows that the reel is queued while the worker generates it.
4. Refresh the gallery after a few seconds. Play the reel or choose **Download MP4**.

Each reel accepts **1–20 JPEG, PNG, or WebP images**, up to **25 megapixels per image** and **32 MiB per request**. The narration can be up to **2,000 characters**.

## How it works

| Step | Implementation |
| --- | --- |
| Accept the upload | Flask receives the form. Pillow validates the images, corrects their orientation, and fits them into a vertical frame without stretching them. |
| Queue the reel | Flask saves the prepared images and script in a local job folder. The web request returns while a separate Python worker processes the job. |
| Generate the voiceover | eSpeak NG synthesizes speech locally. The worker can also use ElevenLabs when an API key is configured. |
| Render the MP4 | FFprobe measures the voiceover length. FFmpeg gives each photo at least one second on screen and exports H.264 video with AAC audio. |
| Serve the result | The Flask gallery lists finished reels for playback and download. |

The interface uses Jinja templates, Bootstrap, CSS, and vanilla JavaScript. The app uses the filesystem for its job queue and media storage.

## Optional ElevenLabs narration

In the worker terminal, activate the environment and enter your API key when `read` waits for input. The key stays out of shell history.

```sh
source .venv/bin/activate
read -rs ELEVENLABS_API_KEY
export ELEVENLABS_API_KEY
python generate_process.py
```

Set `ELEVENLABS_VOICE_ID` before starting the worker to select a different voice. To switch back to offline narration, stop the worker, run `unset ELEVENLABS_API_KEY`, and restart it. ElevenLabs receives the narration text when cloud narration is enabled.

## Project files

| Path | Purpose |
| --- | --- |
| [main.py](main.py) | Web routes, image validation, and gallery status |
| [generate_process.py](generate_process.py) | Job processing and video rendering |
| [text_to_audio.py](text_to_audio.py) | Offline and ElevenLabs voiceover generation |
| [templates/](templates/) and [static/css/](static/css/) | Pages and styles |
| [tests/test_reels.py](tests/test_reels.py) | Upload validation and end-to-end rendering and download tests |

Uploads are saved in `user_uploads/` and finished videos in `static/reels/`. Both folders are excluded from Git. The app is designed for local use with one worker and a shared gallery.

## Tests

With the virtual environment active and FFmpeg, FFprobe, and eSpeak NG on your PATH:

```sh
python -m unittest discover -s tests -v
```

The integration test uploads images, generates a real offline voiceover, verifies the MP4, and checks the download route. [GitHub Actions](.github/workflows/ci.yml) runs the suite on pushes and pull requests.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| The reel stays queued | Confirm the worker is still running in the second terminal, then refresh the gallery. |
| The worker cannot find a command | Check that `ffmpeg`, `ffprobe`, and, for offline narration, `espeak-ng` are on your PATH. |
| ElevenLabs returns HTTP 401 | Update the API key or switch to offline narration. Restart the worker and submit the reel again. |
| Port 5000 is busy | Start Flask with `python -m flask --app main run --port 5001` and open [localhost:5001](http://127.0.0.1:5001/). |
