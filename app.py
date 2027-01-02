import os
import traceback
import asyncio
import requests
import urllib.parse
from io import BytesIO
from PIL import Image, ImageDraw
from PIL import Image, ImageDraw

if not hasattr(Image, 'ANTIALIAS'):
    Image.ANTIALIAS = Image.LANCZOS
import edge_tts
from deep_translator import GoogleTranslator
from flask import Flask, request, send_file, jsonify
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

app = Flask(__name__)

POLLINATIONS_API_KEY = os.environ.get("POLLINATIONS_API_KEY", "")

async def create_real_voice(text, output_audio):
    marathi_words = ["आहे", "आहेत", "होता", "होती", "करत", "खेळत", "पाऊस", "हत्ती", "माकड", "शेतकरी", "मुलगा", "कथा", "स्वप्न", "शहर", "ससे", "जंगल"]
    if any(word in text for word in marathi_words):
        voice = "mr-IN-ManoharNeural"
    else:
        voice = "hi-IN-MadhurNeural"
        
    communicate = edge_tts.Communicate(text, voice, rate="-5%")
    await communicate.save(output_audio)

def generate_hq_2d_cartoon(english_prompt, scene_num):
    angles = [
        "wide establishing shot, full scenery",
        "medium dynamic shot, expressive character",
        "close-up emotional shot, dramatic lighting"
    ]
    angle = angles[(scene_num - 1) % 3]
    
    styled_prompt = (
        f"Pixar and Disney 2D digital illustration style, Indian character, "
        f"{english_prompt}, {angle}, golden hour warm sunlight, soft shadows, "
        f"highly detailed background, clean lineart, vibrant realistic colors"
    )
    
    encoded_prompt = urllib.parse.quote(styled_prompt)
    base_host = "gen.pollinations.ai"
    image_url = f"https://{base_host}/image/{encoded_prompt}?model=flux&width=576&height=1024&seed={scene_num * 77}"
    
    img_path = f"hq_scene_{scene_num}.jpg"
    try:
        headers = {
            "Authorization": f"Bearer {POLLINATIONS_API_KEY}",
            "User-Agent": "Mozilla/5.0"
        }
        response = requests.get(image_url, headers=headers, timeout=60)
        response.raise_for_status()
        img = Image.open(BytesIO(response.content)).convert("RGB").resize((576, 1024))
        img.save(img_path, quality=92)
    except Exception as img_err:
        print(f"Image fetch failed: {img_err}", flush=True)
        img = Image.new("RGB", (576, 1024), color=(35, 65, 110))
        draw = ImageDraw.Draw(img)
        draw.ellipse((160, 200, 416, 456), fill=(255, 200, 80))
        img.save(img_path, quality=92)
        
    return img_path

@app.route("/generate", methods=["GET"])
def generate_video():
    user_text = request.args.get("text", "Ek yuva apne ghar ki khidki se chamakte hue shehar ko dekh raha hai")

    audio_file = "voice.mp3"
    output_video = "hq_cartoon_video.mp4"
    clips = []

    try:
        try:
            english_prompt = GoogleTranslator(source='auto', target='en').translate(user_text)
        except Exception:
            english_prompt = user_text

        asyncio.run(create_real_voice(user_text, audio_file))
        audio_clip = AudioFileClip(audio_file)
        
        total_duration = max(9.0, audio_clip.duration + 0.5)
        num_scenes = 3
        scene_duration = total_duration / num_scenes

        for i in range(num_scenes):
            img_path = generate_hq_2d_cartoon(english_prompt, i + 1)
            clip = ImageClip(img_path).set_duration(scene_duration)
            clip = clip.resize(lambda t: 1 + 0.03 * t)
            clips.append(clip)

        final_video = concatenate_videoclips(clips, method="compose")
        final_video = final_video.set_audio(audio_clip)

        final_video.write_videofile(output_video, fps=24, codec="libx264", audio_codec="aac", preset="fast")

        return send_file(output_video, mimetype="video/mp4", as_attachment=True)

    except Exception as e:
        err_details = traceback.format_exc()
        print("SERVER ERROR:", err_details, flush=True)
        return jsonify({"error": str(e)}), 500

    finally:
        for clip in clips:
            clip.close()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
