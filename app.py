import os
import asyncio
import requests
import edge_tts
from flask import Flask, request, send_file
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

app = Flask(__name__)

async def create_voice(text, output_audio, lang="hi"):
    voice = "hi-IN-MadhurNeural" if lang == "hi" else "mr-IN-ManoharNeural"
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_audio)

@app.route('/generate', methods=['GET'])
def generate_video():
    prompt_text = request.args.get('text', 'Ek garib kisan aur uska beta gaon mein rehte the.')
    lang = request.args.get('lang', 'hi')

    audio_file = "voice.mp3"
    output_video = "cartoon_2min.mp4"

    asyncio.run(create_voice(prompt_text, audio_file, lang))
    audio_clip = AudioFileClip(audio_file)
    
    total_duration = max(audio_clip.duration, 120.0)
    num_scenes = 10
    scene_duration = total_duration / num_scenes

    clips = []
    for i in range(num_scenes):
        img_url = f"https://pollinations.ai_{prompt_text}_scene_{i+1}?width=1280&height=720&nologo=true"
        img_path = f"scene_{i}.jpg"
        
        img_data = requests.get(img_url).content
        with open(img_path, 'wb') as f:
            f.write(img_data)

        clip = ImageClip(img_path).set_duration(scene_duration)
        clips.append(clip)

    final_video = concatenate_videoclips(clips, method="compose")
    final_video = final_video.set_audio(audio_clip)
    final_video.write_videofile(output_video, fps=24, codec="libx264", audio_codec="aac")

    return send_file(output_video, mimetype='video/mp4')

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 7860))
    app.run(host='0.0.0.0', port=port)
