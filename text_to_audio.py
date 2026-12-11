import os

from elevenlabs.client import ElevenLabs


def text_to_speech_file(text, output_path):
    client = ElevenLabs(api_key=os.environ["ELEVENLABS_API_KEY"], timeout=60)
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
