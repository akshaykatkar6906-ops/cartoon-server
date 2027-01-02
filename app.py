def generate_free_2d_cartoon(english_prompt, scene_num):
    angles = [
        "full body shot, cinematic wide angle",
        "medium shot, expressive character emotion",
        "close-up dramatic lighting shot"
    ]
    angle = angles[(scene_num - 1) % 3]
    
    styled_prompt = (
        f"High quality modern 2D anime and Disney 2D cartoon illustration, Indian character, "
        f"{english_prompt}, {angle}, golden hour warm sunlight through window, "
        f"clean lineart, soft cel shading, detailed 2D background art, vibrant colors"
    )
    
    encoded_prompt = urllib.parse.quote(styled_prompt)
    # योग्य Pollinations इमेज लिंक
    image_url = f"https://pollinations.ai{encoded_prompt}?width=720&height=1280&nologo=true&seed={scene_num * 42}"
    
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(image_url, headers=headers, timeout=90)
    response.raise_for_status()
    
    img = Image.open(BytesIO(response.content)).resize((720, 1280))
    img_path = f"free_2d_scene_{scene_num}.png"
    img.save(img_path)
    return img_path
