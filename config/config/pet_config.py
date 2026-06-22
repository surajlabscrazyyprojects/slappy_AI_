"""
NEO PET CONFIGURATION
=====================
Easily customize your AI pet's appearance and behavior here!
"""

# 🎨 PET APPEARANCE SETTINGS
PET_SETTINGS = {
    "default_size": (80, 80),  # Width, Height of pet
    "animation_fps": 12,       # Frames per second for smooth animation
    "idle_interval": 3000,     # milliseconds between idle animation changes
}

# 📂 GIF ANIMATION SEQUENCES
# Add your GIF paths here. The pet will cycle through these automatically!
ANIMATIONS = {
    "idle": [
        "assets/gifs/idle_1.gif",
        "assets/gifs/idle_2.gif",
        "assets/gifs/idle_3.gif",
        "assets/gifs/breathing.gif",
    ],
    
    "listening": [
        "assets/gifs/listening_1.gif",
        "assets/gifs/listening_2.gif",
        "assets/gifs/ear_perk.gif",
    ],
    
    "speaking": [
        "assets/gifs/talking_1.gif",
        "assets/gifs/talking_2.gif",
        "assets/gifs/mouth_move.gif",
    ],
    
    "thinking": [
        "assets/gifs/thinking_1.gif",
        "assets/gifs/thinking_2.gif",
        "assets/gifs/processing.gif",
    ],
    
    "happy": [
        "assets/gifs/happy_1.gif",
        "assets/gifs/excited.gif",
        "assets/gifs/dance.gif",
    ],
    
    "sleeping": [
        "assets/gifs/sleep_1.gif",
        "assets/gifs/sleep_2.gif",
        "assets/gifs/zzz.gif",
    ],
    
    "error": [
        "assets/gifs/confused.gif",
        "assets/gifs/error.gif",
    ],
    
    "hover": [
        "assets/gifs/curious.gif",
        "assets/gifs/look_up.gif",
    ],
}

# 🌐 MASSIVE WEBSITE DIRECT ACCESS LIST
# Say "open [keyword]" to instantly open these!
WEBSITES = {
    # Social Media
    "instagram": "https://www.instagram.com",
    "insta": "https://www.instagram.com",
    "pinterest": "https://www.pinterest.com",
    "pint": "https://www.pinterest.com",
    "twitter": "https://twitter.com",
    "x": "https://twitter.com",
    "facebook": "https://www.facebook.com",
    "fb": "https://www.facebook.com",
    "tiktok": "https://www.tiktok.com",
    "snapchat": "https://www.snapchat.com",
    "reddit": "https://www.reddit.com",
    "linkedin": "https://www.linkedin.com",
    "discord": "https://discord.com",
    
    # Video & Streaming
    "youtube": "https://www.youtube.com",
    "yt": "https://www.youtube.com",
    "netflix": "https://www.netflix.com",
    "prime": "https://www.primevideo.com",
    "amazon prime": "https://www.primevideo.com",
    "hotstar": "https://www.hotstar.com",
    "disney": "https://www.disneyplus.com",
    "twitch": "https://www.twitch.tv",
    "vimeo": "https://vimeo.com",
    
    # Music
    "spotify": "https://open.spotify.com",
    "spotify home": "https://open.spotify.com",
    "soundcloud": "https://soundcloud.com",
    "apple music": "https://music.apple.com",
    "youtube music": "https://music.youtube.com",
    
    # Shopping
    "amazon": "https://www.amazon.com",
    "flipkart": "https://www.flipkart.com",
    "ebay": "https://www.ebay.com",
    "aliexpress": "https://www.aliexpress.com",
    "myntra": "https://www.myntra.com",
    "ajio": "https://www.ajio.com",
    
    # Productivity & Work
    "gmail": "https://mail.google.com",
    "mail": "https://mail.google.com",
    "google drive": "https://drive.google.com",
    "drive": "https://drive.google.com",
    "google docs": "https://docs.google.com",
    "docs": "https://docs.google.com",
    "google sheets": "https://sheets.google.com",
    "sheets": "https://sheets.google.com",
    "notion": "https://www.notion.so",
    "trello": "https://trello.com",
    "slack": "https://slack.com",
    "zoom": "https://zoom.us",
    "teams": "https://teams.microsoft.com",
    "meet": "https://meet.google.com",
    
    # Development & Coding
    "github": "https://github.com",
    "gitlab": "https://gitlab.com",
    "stackoverflow": "https://stackoverflow.com",
    "stack overflow": "https://stackoverflow.com",
    "codepen": "https://codepen.io",
    "replit": "https://replit.com",
    "codesandbox": "https://codesandbox.io",
    
    # Learning & Education
    "coursera": "https://www.coursera.org",
    "udemy": "https://www.udemy.com",
    "khan academy": "https://www.khanacademy.org",
    "edx": "https://www.edx.org",
    "w3schools": "https://www.w3schools.com",
    "geeksforgeeks": "https://www.geeksforgeeks.org",
    "medium": "https://medium.com",
    "quora": "https://www.quora.com",
    
    # News & Information
    "google news": "https://news.google.com",
    "reddit news": "https://www.reddit.com/r/news",
    "bbc": "https://www.bbc.com",
    "cnn": "https://www.cnn.com",
    "techcrunch": "https://techcrunch.com",
    
    # Design & Creativity
    "figma": "https://www.figma.com",
    "canva": "https://www.canva.com",
    "behance": "https://www.behance.net",
    "dribbble": "https://dribbble.com",
    "unsplash": "https://unsplash.com",
    "pexels": "https://www.pexels.com",
    
    # AI Tools
    "chatgpt": "https://chat.openai.com",
    "gpt": "https://chat.openai.com",
    "gemini": "https://gemini.google.com",
    "bard": "https://bard.google.com",
    "claude": "https://claude.ai",
    "midjourney": "https://www.midjourney.com",
    "leonardo": "https://leonardo.ai",
    
    # Maps & Travel
    "google maps": "https://maps.google.com",
    "maps": "https://maps.google.com",
    "maps india": "https://maps.google.com",
    "tripadvisor": "https://www.tripadvisor.com",
    "booking": "https://www.booking.com",
    
    # Finance
    "google pay": "https://pay.google.com",
    "gpay": "https://pay.google.com",
    "phonepe": "https://www.phonepe.com",
    "paytm": "https://paytm.com",
    "zerodha": "https://zerodha.com",
    "groww": "https://groww.in",
    
    # Entertainment & Fun
    "9gag": "https://9gag.com",
    "imgur": "https://imgur.com",
    "tumblr": "https://www.tumblr.com",
    
    # Search Engines
    "google": "https://www.google.com",
    "bing": "https://www.bing.com",
    "duckduckgo": "https://duckduckgo.com",
    "yahoo": "https://www.yahoo.com",
    
    # Cloud Storage
    "dropbox": "https://www.dropbox.com",
    "onedrive": "https://onedrive.live.com",
    "icloud": "https://www.icloud.com",
    
    # Email (Other)
    "outlook": "https://outlook.live.com",
    "yahoo mail": "https://mail.yahoo.com",
    
    # Special Shortcuts (User's Personal)
    "project": "D:\\CODING\\HTML",
    "study channel": "https://www.youtube.com/@LearnandShareeducation",
    "maths chapter 2": "https://www.youtube.com/watch?v=qF5HleNOjRA",
    "papa video": "https://www.youtube.com/watch?v=qF5HleNOjRA",
    "sunflower": "https://open.spotify.com/search/sunflower",
    "whatsapp web": "https://web.whatsapp.com",
    "wa": "https://web.whatsapp.com",
}

# 🎭 PERSONALITY SETTINGS
PET_PERSONALITY = {
    "name": "Neo",
    "greeting_messages": [
        "Hey Suraj! Ready to rock? 🎸",
        "Yo! What's up? 😎",
        "Hello hello! Let's do this! 🚀",
        "Suraj! I'm here and ready! 💪",
    ],
    "goodbye_messages": [
        "See you later! 👋",
        "Bye bye! Come back soon! 😊",
        "Take care! 🌟",
        "Until next time! 🎉",
    ],
    "thank_you_responses": [
        "Anytime! 😊",
        "Happy to help! 🎯",
        "No problem! 👍",
        "You got it! ✨",
    ],
}

# 🎨 UI COLOR THEMES
THEMES = {
    "default": {
        "bg_color": "#f5f7fa",
        "text_color": "#0f172a",
        "accent_color": "#2563eb",
        "border_color": "#e2e8f0",
        "shadow_color": "#cbd5e1",
    },
    "dark": {
        "bg_color": "#1e293b",
        "text_color": "#f8fafc",
        "accent_color": "#3b82f6",
        "border_color": "#334155",
        "shadow_color": "#0f172a",
    },
    "cute_pink": {
        "bg_color": "#fce7f3",
        "text_color": "#831843",
        "accent_color": "#ec4899",
        "border_color": "#fbcfe8",
        "shadow_color": "#f9a8d4",
    },
    "nature_green": {
        "bg_color": "#dcfce7",
        "text_color": "#14532d",
        "accent_color": "#22c55e",
        "border_color": "#bbf7d0",
        "shadow_color": "#86efac",
    },
}