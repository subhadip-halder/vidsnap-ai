import os
import subprocess

from elevenlabs.client import ElevenLabs


def text_to_speech_file(text, directory):
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        output_path = directory / "audio.wav"
        subprocess.run(
            ["espeak-ng", "-w", str(output_path), "--stdin"],
            input=text.encode("utf-8"), check=True, timeout=60,
        )
        return output_path

    output_path = directory / "audio.mp3"
    client = ElevenLabs(api_key=api_key, timeout=60)
    response = client.text_to_speech.convert(
        voice_id=os.environ.get("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB"),
        output_format="mp3_44100_128",
        model_id="eleven_turbo_v2_5",
        text=text,
    )
    with output_path.open("wb") as audio:
        for chunk in response:
            if chunk:
                audio.write(chunk)
    return output_path
