import os
import asyncio
import requests
from urllib.parse import quote
import edge_tts

from flask import Flask, request, send_file, jsonify
from moviepy.editor import (
    ImageClip,
    AudioFileClip,
    concatenate_videoclips
)

app = Flask(__name__)

API_KEY = os.environ.get("POLLINATIONS_API_KEY")

async def create_voice(text, output_audio, lang="hi"):
    voice = (
        "hi-IN-MadhurNeural"
        if lang == "hi"
        else "mr-IN-ManoharNeural"
    )

    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_audio)


@app.route("/generate", methods=["GET"])
def generate_video():

    prompt_text = request.args.get(
        "text",
        "Ek garib kisan aur uska beta gaon mein rehte the."
    )

    lang = request.args.get("lang", "hi")

    if not API_KEY:
        return jsonify({
            "error": "Pollinations API key missing"
        }), 500

    audio_file = "voice.mp3"
    output_video = "cartoon_15sec.mp4"

    clips = []

    try:
        # Generate Hindi or Marathi voice
        asyncio.run(
            create_voice(prompt_text, audio_file, lang)
        )

        audio_clip = AudioFileClip(audio_file)

        # Exactly 15 seconds
        total_duration = 15
        num_scenes = 3
        scene_duration = 5

        for i in range(num_scenes):

            scene_prompt = (
                f"2D cartoon animation, Indian village, "
                f"{prompt_text}, scene {i+1}, "
                f"colorful children's cartoon, "
                f"consistent characters, 16:9"
            )

            img_url = (
                "https://gen.pollinations.ai/image/"
                + quote(scene_prompt, safe="")
                + "?width=768&height=432"
                + "&model=black-forest-labs/flux.1-schnell"
            )

            headers = {
                "Authorization": f"Bearer {API_KEY}"
            }

            response = requests.get(
                img_url,
                headers=headers,
                timeout=180
            )

            response.raise_for_status()

            img_path = f"scene_{i}.jpg"

            with open(img_path, "wb") as f:
                f.write(response.content)

            clip = ImageClip(img_path).set_duration(
                scene_duration
            )

            clips.append(clip)

        # Join scenes
        final_video = concatenate_videoclips(
            clips,
            method="compose"
        )

        # Add voice
        voice_clip = audio_clip.subclip(
            0, min(audio_clip.duration, total_duration)
        )

        final_video = final_video.set_audio(voice_clip)

        final_video.write_videofile(
            output_video,
            fps=24,
            codec="libx264",
            audio_codec="aac"
        )

        return send_file(
            output_video,
            mimetype="video/mp4",
            as_attachment=True
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        for clip in clips:
            clip.close()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    app.run(host="0.0.0.0", port=port)
