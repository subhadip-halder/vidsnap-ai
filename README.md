# VidSnap AI

A Flask app that combines uploaded photos with ElevenLabs narration and exports a vertical MP4 using FFmpeg.

## Setup

Install Python 3.11 or newer and FFmpeg with `ffprobe` and the `libx264` encoder. On macOS with Homebrew, run `brew install python ffmpeg`.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Start the web app:

```sh
python main.py
```

In a second terminal, activate the same environment, set your ElevenLabs API key, and start one worker. In Bash or Zsh, you can enter the key without echoing it or saving it in shell history:

```sh
source .venv/bin/activate
read -rs ELEVENLABS_API_KEY
export ELEVENLABS_API_KEY
python generate_process.py
```

Paste the key and press Enter after the `read` command. Set `ELEVENLABS_VOICE_ID` to override the default voice.

## Create a reel

Open http://127.0.0.1:5000/create, upload up to 20 JPEG, PNG or WebP images in slideshow order, and enter your narration. Refresh the gallery to see the finished MP4. Total upload size is limited to 32 MB and narration to 2,000 characters.

If processing fails, check the worker's terminal and submit the reel again after fixing the cause. Uploads and generated videos are stored locally in `user_uploads/` and `static/reels/`.

The app is configured for local use. The gallery is shared by anyone who can access the app, and each narration request uses your ElevenLabs account.
