import os
import gc
import PIL.Image

# ANTIALIAS एरर कायमचा घालवण्यासाठी हा पॅच जोडला आहे
if not hasattr(PIL.Image, 'ANTIALIAS'):
    PIL.Image.ANTIALIAS = PIL.Image.LANCZOS

import requests
from urllib.parse import quote
from gtts import gTTS
from flask import Flask, request, send_file, jsonify
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

app = Flask(__name__)

API_KEY = os.environ.get("POLLINATIONS_API_KEY")

def create_voice(text, output_audio, lang="hi"):
    tts_lang = "hi" if lang == "hi" else "mr"
    tts = gTTS(text=text, lang=tts_lang, slow=False)
    tts.save(output_audio)

def add_zoom_animation(image_path, duration):
    base_clip = ImageClip(image_path).set_duration(duration)
    w, h = base_clip.size
    animated_clip = base_clip.resize(lambda t: 1 + 0.04 * t)
    animated_clip = animated_clip.set_position(("center", "center"))
    return animated_clip.on_color(size=(w, h), color=(0, 0, 0), pos=("center", "center"))

@app.route("/", methods=["GET"])
def home():
    return "2D Cartoon Animation Server is Running!", 200

@app.route("/generate", methods=["GET"])
def generate_video():
    prompt_text = request.args.get(
        "text",
        "Ek pyara bandar jungle mein ghoom raha hai."
    )
    lang = request.args.get("lang", "hi")

    if not API_KEY:
        return jsonify({"error": "Pollinations API key missing"}), 500

    audio_file = "voice.mp3"
    output_video = "cartoon_10sec.mp4"
    clips = []
    audio_clip = None
    final_video = None

    try:
        # 1. Generate Voice
        create_voice(prompt_text, audio_file, lang)
        audio_clip = AudioFileClip(audio_file)

        # 2. Generate 2 Animated 2D Cartoon Scenes (5 sec each = 10 sec total)
        total_duration = 10
        num_scenes = 2
        scene_duration = 5

        base_url = "https://" + "gen.pollinations.ai/image/"

        for i in range(num_scenes):
            scene_prompt = (
                f"2D cartoon animation background and characters, "
                f"{prompt_text}, scene {i+1}, "
                f"vibrant colorful kids storybook illustration, "
                f"clean vector art style, expressive characters"
            )

            img_url = (
                base_url
                + quote(scene_prompt, safe="")
                + "?width=512&height=288&nologo=true&model=black-forest-labs/flux.1-schnell"
            )

            headers = {"Authorization": f"Bearer {API_KEY}"}
            response = requests.get(img_url, headers=headers, timeout=180)
            response.raise_for_status()

            img_path = f"scene_{i}.jpg"
            with open(img_path, "wb") as f:
                f.write(response.content)

            anim_clip = add_zoom_animation(img_path, scene_duration)
            clips.append(anim_clip)

        # 3. Join Animated Scenes
        final_video = concatenate_videoclips(clips, method="compose")

        # 4. Sync Voice Audio with Video
        voice_duration = min(audio_clip.duration, total_duration)
        voice_clip = audio_clip.subclip(0, voice_duration)
        final_video = final_video.set_audio(voice_clip)

        # 5. Export Lightweight 10-sec Animated MP4
        final_video.write_videofile(
            output_video,
            fps=12,
            codec="libx264",
            audio_codec="aac",
            preset="ultrafast",
            threads=1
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
            try:
                clip.close()
            except Exception:
                pass
        if audio_clip:
            try:
                audio_clip.close()
            except Exception:
                pass
        if final_video:
            try:
                final_video.close()
            except Exception:
                pass
        gc.collect()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
