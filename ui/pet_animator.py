import tkinter as tk
from PIL import Image, ImageTk, ImageSequence
import os
import threading
import time
from config.config.pet_config import ANIMATIONS, PET_SETTINGS, PET_PERSONALITY

class PetAnimator:
    def __init__(self, canvas):
        self.canvas = canvas
        self.current_animation = "idle"
        self.is_animating = False
        self.animation_job = None
        self.current_frame = 0
        self.frames = []
        self.gif_label = None
        
        # Create pet image container
        self.pet_image_id = None
        self.photo_images = []  # Keep references to prevent garbage collection
        
        # Animation state
        self.state = "idle"
        self.hover_state = False
        
        # Load default animation
        self.load_animation("idle")
        self.start_animation()
    
    def load_animation(self, animation_type):
        """Load GIF frames for a specific animation type"""
        self.current_animation = animation_type
        self.frames = []
        self.photo_images = []
        
        gif_list = ANIMATIONS.get(animation_type, ANIMATIONS["idle"])
        
        for gif_path in gif_list:
            if os.path.exists(gif_path):
                try:
                    gif = Image.open(gif_path)
                    for frame in ImageSequence.Iterator(gif):
                        # Resize to pet size
                        frame = frame.resize(PET_SETTINGS["default_size"], Image.Resampling.LANCZOS)
                        photo = ImageTk.PhotoImage(frame)
                        self.frames.append(photo)
                except Exception as e:
                    print(f"Error loading {gif_path}: {e}")
        
        # Fallback if no frames loaded
        if not self.frames:
            self.create_fallback_pet()
    
    def create_fallback_pet(self):
        """Create a simple colored circle as fallback if GIFs not found"""
        size = PET_SETTINGS["default_size"][0]
        # Create a cute circle using canvas
        if self.pet_image_id:
            self.canvas.delete(self.pet_image_id)
        
        self.pet_image_id = self.canvas.create_oval(
            10, 10, size-10, size-10,
            fill="#3b82f6", outline="#1e40af", width=3
        )
        # Add eyes
        self.canvas.create_oval(25, 30, 35, 40, fill="white")
        self.canvas.create_oval(45, 30, 55, 40, fill="white")
        self.canvas.create_oval(28, 33, 32, 37, fill="black")
        self.canvas.create_oval(48, 33, 52, 37, fill="black")
        # Add smile
        self.canvas.create_arc(25, 45, 55, 60, start=0, extent=-180, style=tk.ARC, width=3)
    
    def start_animation(self):
        """Start the animation loop"""
        if self.frames:
            self.animate_frame()
    
    def animate_frame(self):
        """Cycle through animation frames"""
        if self.frames:
            frame = self.frames[self.current_frame]
            
            # Create or update pet image
            if self.gif_label is None:
                self.gif_label = self.canvas.create_image(
                    PET_SETTINGS["default_size"][0]//2 + 10,
                    PET_SETTINGS["default_size"][1]//2 + 10,
                    image=frame,
                    anchor=tk.CENTER
                )
            else:
                self.canvas.itemconfig(self.gif_label, image=frame)
            
            self.current_frame = (self.current_frame + 1) % len(self.frames)
            
            # Schedule next frame
            fps = PET_SETTINGS["animation_fps"]
            self.animation_job = self.canvas.after(1000//fps, self.animate_frame)
    
    def set_state(self, new_state):
        """Change pet's emotional state"""
        if new_state != self.state:
            self.state = new_state
            self.load_animation(new_state)
            self.start_animation()
    
    def stop_animation(self):
        """Stop the animation"""
        if self.animation_job:
            self.canvas.after_cancel(self.animation_job)
            self.animation_job = None
    
    def react_to_hover(self, is_hovering):
        """React when mouse hovers over pet"""
        self.hover_state = is_hovering
        if is_hovering:
            self.set_state("hover")
        else:
            self.set_state("idle")
    
    def react_to_listening(self):
        """React when assistant is listening"""
        self.set_state("listening")
    
    def react_to_speaking(self):
        """React when assistant is speaking"""
        self.set_state("speaking")
    
    def react_to_thinking(self):
        """React when processing command"""
        self.set_state("thinking")
    
    def react_to_happy(self):
        """Show happy animation"""
        self.set_state("happy")
        # Return to idle after 2 seconds
        self.canvas.after(2000, lambda: self.set_state("idle"))
    
    def react_to_error(self):
        """Show error/confused animation"""
        self.set_state("error")
        # Return to idle after 1.5 seconds
        self.canvas.after(1500, lambda: self.set_state("idle"))
    
    def react_to_sleeping(self):
        """Show sleeping animation"""
        self.set_state("sleeping")
    
    def wake_up(self):
        """Wake up from sleeping"""
        self.set_state("idle")
        self.react_to_happy()