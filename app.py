import os
import asyncio
import requests
import urllib.parse
from io import BytesIO
from PIL import Image
import edge_tts
from deep_translator import GoogleTranslator
from flask import Flask, request, send_file, jsonify
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

app = Flask(__name__)

async def create_real_voice(text, output_audio):
    # मजकूर मराठीत आहे की हिंदीत ते ओळखून खऱ्या माणसासारखा नैसर्गिक आवाज निवडणे
    marathi_words = ["आहे", "आहेत", "होता", "होती", "करत", "खेळत", "पाऊस", "हत्ती", "माकड", "शेतकरी", "मुलगा", "कथा", "स्वप्न", "शहर"]
    if any(word in text for word in marathi_words):
        voice = "mr-IN-ManoharNeural" # नैसर्गिक मराठी आवाज
    else:
        voice = "hi-IN-MadhurNeural"  # नैसर्गिक हिंदी आवाज
        
    communicate = edge_tts.Communicate(text, voice, rate="-5%", pitch="+0Hz")
    await communicate.save(output_audio)

def generate_free_2d_cartoon(english_prompt, scene_num):
    angles = [
        "full body shot, cinematic wide angle",
        "medium shot, expressive character emotion",
        "close-up dramatic lighting shot"
    ]
    angle = angles[(scene_num - 1) % 3]
    
    # फोटोसारखा आधुनिक 2D कार्टून आणि उबदार प्रकाशयोजनेचा प्रॉम्ट
    styled_prompt = (
        f"High quality modern 2D anime and Disney 2D cartoon illustration, Indian character, "
        f"{english_prompt}, {angle}, golden hour warm sunlight through window, "
        f"clean lineart, soft cel shading, detailed 2D background art, vibrant colors"
    )
    
    encoded_prompt = urllib.parse.quote(styled_prompt)
    # पूर्णपणे मोफत AI इमेज लिंक (कोणतीही API Key लागत नाही)
    image_url = f"https://pollinations.ai{encoded_prompt}?width=720&height=1280&nologo=true&seed={scene_num * 42}"
    
    response = requests.get(image_url, timeout=90)
    response.raise_for_status()
    
    img = Image.open(BytesIO(response.content)).resize((720, 1280))
    img_path = f"free_2d_scene_{scene_num}.png"
    img.save(img_path)
    return img_path

@app.route("/generate", methods=["GET"])
def generate_video():
    user_text = request.args.get("text", "Ek yuva apne office ki khidki se shehar ko dekh kar apne sapno ke bare mein soch raha hai")

    audio_file = "real_voice.mp3"
    output_video = "free_2d_cartoon.mp4"
    clips = []

    try:
        # १. युजरच्या वाक्याचे इंग्रजीत अचूक भाषांतर करणे
        english_prompt = GoogleTranslator(source='auto', target='en').translate(user_text)

        # २. खऱ्या माणसासारखा (Real) आवाज तयार करणे
        asyncio.run(create_real_voice(user_text, audio_file))
        audio_clip = AudioFileClip(audio_file)
        
        total_duration = max(9.0, audio_clip.duration + 0.5)
        num_scenes = 3
        scene_duration = total_duration / num_scenes

        # ३. ३ मोफत 2D कार्टून दृश्ये तयार करून त्यांना स्मूद झूम अ‍ॅनिमेशन देणे
        for i in range(num_scenes):
            img_path = generate_free_2d_cartoon(english_prompt, i + 1)
            clip = ImageClip(img_path).set_duration(scene_duration)
            clip = clip.resize(lambda t: 1 + 0.03 * t)
            clips.append(clip)

        # ४. दृश्ये आणि आवाज एकत्र करून MP4 व्हिडिओ तयार करणे
        final_video = concatenate_videoclips(clips, method="compose")
        final_video = final_video.set_audio(audio_clip)

        final_video.write_videofile(output_video, fps=24, codec="libx264", audio_codec="aac")

        return send_file(output_video, mimetype="video/mp4", as_attachment=True)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        for clip in clips:
            clip.close()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    app.run(host="0.0.0.0", port=port)
