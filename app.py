import os
import traceback
import asyncio
import requests
import urllib.parse
from io import BytesIO
from PIL import Image, ImageDraw
import edge_tts
from deep_translator import GoogleTranslator
from flask import Flask, request, send_file, jsonify
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

app = Flask(__name__)

async def create_real_voice(text, output_audio):
    marathi_words = ["आहे", "आहेत", "होता", "होती", "करत", "खेळत", "पाऊस", "हत्ती", "माकड", "शेतकरी", "मुलगा", "कथा", "स्वप्न", "शहर", "ससे", "जंगल"]
    if any(word in text for word in marathi_words):
        voice = "mr-IN-ManoharNeural"
    else:
        voice = "hi-IN-MadhurNeural"
        
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_audio)

def generate_free_2d_cartoon(english_prompt, scene_num):
    angles = ["wide shot", "medium shot", "close-up shot"]
    angle = angles[(scene_num - 1) % 3]
    
    styled_prompt = (
        f"Modern 2D anime cartoon illustration, Indian character, "
        f"{english_prompt}, {angle}, warm sunlight, clean lineart, vibrant colors"
    )
    
    encoded_prompt = urllib.parse.quote(styled_prompt)
    image_url = f"https://pollinations.ai{encoded_prompt}?width=540&height=960&nologo=true&seed={scene_num * 99}"
    
    img_path = f"scene_{scene_num}.jpg"
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(image_url, headers=headers, timeout=45)
        response.raise_for_status()
        img = Image.open(BytesIO(response.content)).convert("RGB").resize((540, 960))
        img.save(img_path, quality=85)
    except Exception as img_err:
        print(f"Image fetch failed: {img_err}", flush=True)
        # जर फ्री इमेज सर्व्हर स्लो असेल तर सुंदर ग्रेडियंट बॅकग्राउंड तयार करणे (क्रॅश टाळण्यासाठी)
        img = Image.new("RGB", (540, 960), color=(35, 65, 110) if scene_num == 1 else (85, 50, 95))
        draw = ImageDraw.Draw(img)
        draw.ellipse((150, 150, 390, 390), fill=(255, 200, 80))
        img.save(img_path, quality=85)
        
    return img_path

@app.route("/generate", methods=["GET"])
def generate_video():
    user_text = request.args.get("text", "Ek pyara bandar jungle mein khel raha hai")

    audio_file = "voice.mp3"
    output_video = "cartoon_video.mp4"
    clips = []

    try:
        try:
            english_prompt = GoogleTranslator(source='auto', target='en').translate(user_text)
        except Exception:
            english_prompt = user_text

        asyncio.run(create_real_voice(user_text, audio_file))
        audio_clip = AudioFileClip(audio_file)
        
        total_duration = max(8.0, audio_clip.duration + 0.5)
        num_scenes = 2
        scene_duration = total_duration / num_scenes

        for i in range(num_scenes):
            img_path = generate_free_2d_cartoon(english_prompt, i + 1)
            clip = ImageClip(img_path).set_duration(scene_duration)
            clips.append(clip)

        final_video = concatenate_videoclips(clips, method="compose")
        final_video = final_video.set_audio(audio_clip)

        final_video.write_videofile(output_video, fps=15, codec="libx264", audio_codec="aac", preset="ultrafast")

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
