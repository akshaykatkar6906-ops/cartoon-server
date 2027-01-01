import os
import gc
import math
import PIL.Image
import PIL.ImageDraw

if not hasattr(PIL.Image, 'ANTIALIAS'):
    PIL.Image.ANTIALIAS = PIL.Image.LANCZOS

from gtts import gTTS
from flask import Flask, request, send_file, jsonify
from moviepy.editor import VideoClip, AudioFileClip
import numpy as np

app = Flask(__name__)

def create_voice(text, output_audio, lang="hi"):
    tts_lang = "hi" if lang == "hi" else "mr"
    tts = gTTS(text=text, lang=tts_lang, slow=False)
    tts.save(output_audio)

def draw_cartoon_frame(t, width=512, height=288):
    # 1. निळे आकाश (Sky Background)
    img = PIL.Image.new("RGB", (width, height), (135, 206, 250))
    draw = PIL.ImageDraw.Draw(img)

    # 2. चमकणारा सूर्य (Sun)
    draw.ellipse([410, 20, 465, 75], fill=(255, 223, 0), outline=(255, 165, 0), width=3)

    # 3. सरकणारे पांढरे ढग (Moving Clouds)
    cloud_x1 = int((50 + t * 18) % (width + 100)) - 50
    cloud_x2 = int((280 + t * 12) % (width + 100)) - 50
    for cx, cy in [(cloud_x1, 45), (cloud_x2, 65)]:
        draw.ellipse([cx, cy, cx+45, cy+28], fill=(255, 255, 255))
        draw.ellipse([cx+20, cy-10, cx+70, cy+28], fill=(255, 255, 255))
        draw.ellipse([cx+45, cy, cx+85, cy+28], fill=(255, 255, 255))

    # 4. हिरवे डोंगर (Green Hills)
    draw.ellipse([-60, 140, 260, 280], fill=(60, 179, 113))
    draw.ellipse([180, 130, 560, 290], fill=(46, 139, 87))

    # 5. हिरवे मैदान आणि रस्ता (Ground & Path)
    draw.rectangle([0, 210, width, height], fill=(124, 252, 0))
    draw.rectangle([0, 235, width, 275], fill=(222, 184, 135))

    # 6. बाजूचे झाड (Cartoon Tree)
    draw.rectangle([420, 145, 438, 220], fill=(139, 69, 19))
    draw.ellipse([390, 95, 468, 165], fill=(34, 139, 34))

    # 7. चालणारे आणि बोलणारे कार्टून पात्र (Animated Walking & Talking Character)
    char_x = int(70 + t * 28)  # पात्र डावीकडून उजवीकडे चालते
    bounce = int(abs(math.sin(t * 8)) * 6)  # चालताना शरीराची हालचाल
    char_y = 140 - bounce

    # पाय (हालणारे पाय - Walking Legs)
    leg_swing = int(math.sin(t * 10) * 14)
    draw.line([char_x + 15, char_y + 65, char_x + 15 - leg_swing, char_y + 98], fill=(0, 0, 139), width=6)
    draw.line([char_x + 25, char_y + 65, char_x + 25 + leg_swing, char_y + 98], fill=(0, 0, 139), width=6)

    # शरीर / शर्ट (Body)
    draw.rounded_rectangle([char_x + 5, char_y + 28, char_x + 35, char_y + 68], radius=8, fill=(255, 69, 0))

    # हात (हालणारे हात - Waving Arms)
    arm_swing = int(math.cos(t * 10) * 12)
    draw.line([char_x + 5, char_y + 35, char_x - 10, char_y + 52 + arm_swing], fill=(255, 218, 185), width=5)
    draw.line([char_x + 35, char_y + 35, char_x + 50, char_y + 52 - arm_swing], fill=(255, 218, 185), width=5)

    # डोके आणि केस (Head & Hair)
    draw.ellipse([char_x + 2, char_y - 5, char_x + 38, char_y + 30], fill=(255, 218, 185), outline=(0, 0, 0), width=2)
    draw.pieslice([char_x + 2, char_y - 7, char_x + 38, char_y + 15], 180, 360, fill=(40, 25, 15))

    # डोळे (Eyes)
    draw.ellipse([char_x + 12, char_y + 7, char_x + 17, char_y + 13], fill=(0, 0, 0))
    draw.ellipse([char_x + 24, char_y + 7, char_x + 29, char_y + 13], fill=(0, 0, 0))

    # बोलताना उघडझाप करणारे तोंड (Lip-Sync Talking Mouth)
    mouth_open = int(abs(math.sin(t * 14)) * 6) + 1
    draw.ellipse([char_x + 16, char_y + 18, char_x + 25, char_y + 18 + mouth_open], fill=(220, 20, 60))

    return np.array(img)

@app.route("/", methods=["GET"])
def home():
    return "No-AI 2D Cartoon Animation Server is Running!", 200

@app.route("/generate", methods=["GET"])
def generate_video():
    prompt_text = request.args.get(
        "text",
        "Ek chhota ladka jungle ke raste par khushi se chal raha hai."
    )
    lang = request.args.get("lang", "hi")

    audio_file = "voice.mp3"
    output_video = "cartoon_10sec.mp4"
    audio_clip = None
    final_video = None

    try:
        # 1. Generate Voice (Hindi or Marathi)
        create_voice(prompt_text, audio_file, lang)
        audio_clip = AudioFileClip(audio_file)

        # 2. Create 10-second Animated Cartoon Video (No AI needed)
        total_duration = 10
        video_clip = VideoClip(lambda t: draw_cartoon_frame(t), duration=total_duration)

        # 3. Add Voice Audio
        voice_duration = min(audio_clip.duration, total_duration)
        voice_clip = audio_clip.subclip(0, voice_duration)
        final_video = video_clip.set_audio(voice_clip)

        # 4. Export Fast 10-sec MP4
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
