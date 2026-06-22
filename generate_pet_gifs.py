from PIL import Image, ImageDraw
import os

# Ensure the assets/gifs directory exists
os.makedirs("assets/gifs", exist_ok=True)

def create_idle_gif():
    frames = []
    
    # Create 4 frames of animation (a cute bouncing/winking pet)
    for i in range(4):
        # 1. Create a transparent background image (100x100)
        img = Image.new('RGBA', (100, 100), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        # 2. Calculate bounce offset (frames 0 and 2 are lower, 1 and 3 are higher)
        bounce = 2 if i % 2 == 0 else 0
        
        # 3. Draw the body (a cute blue rounded square/circle)
        draw.ellipse([(15, 25 + bounce), (85, 95 + bounce)], fill="#3b82f6", outline="#1d4ed8", width=3)
        
        # 4. Draw the eyes
        if i == 2:  # Wink on frame 2
            # Left eye open
            draw.ellipse([(30, 45 + bounce), (40, 55 + bounce)], fill="white")
            draw.ellipse([(33, 48 + bounce), (37, 52 + bounce)], fill="black")
            # Right eye winking (just a line)
            draw.line([(60, 50 + bounce), (70, 50 + bounce)], fill="white", width=3)
        else:
            # Both eyes open
            draw.ellipse([(30, 45 + bounce), (40, 55 + bounce)], fill="white")
            draw.ellipse([(33, 48 + bounce), (37, 52 + bounce)], fill="black")
            draw.ellipse([(60, 45 + bounce), (70, 55 + bounce)], fill="white")
            draw.ellipse([(63, 48 + bounce), (67, 52 + bounce)], fill="black")
        
        # 5. Draw a cute smile
        draw.arc([(35, 60 + bounce), (65, 80 + bounce)], start=0, end=180, fill="white", width=3)
        
        # 6. Add a little blush
        draw.ellipse([(25, 55 + bounce), (35, 62 + bounce)], fill="#f472b6")
        draw.ellipse([(65, 55 + bounce), (75, 62 + bounce)], fill="#f472b6")
        
        frames.append(img)

    # Save as an animated GIF
    frames[0].save(
        "assets/gifs/idle_1.gif",
        save_all=True,
        append_images=frames[1:],
        duration=200,  # 200ms per frame = 5 FPS (smooth and cute)
        loop=0,        # Loop forever
        transparency=0,
        disposal=2
    )
    print("✅ Successfully generated: assets/gifs/idle_1.gif")

def create_listening_gif():
    frames = []
    for i in range(4):
        img = Image.new('RGBA', (100, 100), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        # Ears perked up, leaning forward slightly
        bounce = 0
        draw.ellipse([(15, 25 + bounce), (85, 95 + bounce)], fill="#22c55e", outline="#15803d", width=3)
        
        # Big attentive eyes
        draw.ellipse([(28, 42 + bounce), (42, 56 + bounce)], fill="white")
        draw.ellipse([(32, 46 + bounce), (38, 52 + bounce)], fill="black")
        draw.ellipse([(58, 42 + bounce), (72, 56 + bounce)], fill="white")
        draw.ellipse([(62, 46 + bounce), (68, 52 + bounce)], fill="black")
        
        # Small "o" mouth (listening)
        draw.ellipse([(42, 65 + bounce), (58, 75 + bounce)], fill="white")
        
        # Sound waves on the side (alternating)
        if i % 2 == 0:
            draw.arc([(5, 40 + bounce), (25, 60 + bounce)], start=90, end=270, fill="#22c55e", width=2)
            draw.arc([(75, 40 + bounce), (95, 60 + bounce)], start=-90, end=90, fill="#22c55e", width=2)
            
        frames.append(img)

    frames[0].save(
        "assets/gifs/listening_1.gif",
        save_all=True,
        append_images=frames[1:],
        duration=150,
        loop=0,
        transparency=0,
        disposal=2
    )
    print("✅ Successfully generated: assets/gifs/listening_1.gif")

if __name__ == "__main__":
    print("🎨 Generating cute Neo pet GIFs...")
    create_idle_gif()
    create_listening_gif()
    print("🎉 Done! Check your 'assets/gifs' folder!")