import speech_recognition as sr
import logging
import threading

logger = logging.getLogger("NeoAssistant")

class VoiceListener:
    def __init__(self, on_command_callback, on_listening_state_change):
        self.on_command = on_command_callback
        self.on_listening_state_change = on_listening_state_change
        
        self.recognizer = sr.Recognizer()
        # --- EXACT TUNING FROM YOUR ORIGINAL SCRIPT FOR MAXIMUM ACCURACY ---
        self.recognizer.energy_threshold = 250          # Catches whispers and quiet voices
        self.recognizer.dynamic_energy_threshold = False # Prevents it from ignoring you in noisy rooms
        self.recognizer.pause_threshold = 0.5           # Stops listening quickly after you finish speaking

    def start_listening(self):
        threading.Thread(target=self._listen_loop, daemon=True).start()
        logger.info("Voice listener thread started.")

    def _listen_loop(self):
        try:
            with sr.Microphone() as source:
                logger.info("Adjusting for ambient noise (please stay quiet for 0.3s)...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.3)
                logger.info("Ambient noise adjusted. Listening started.")
                
                while True:
                    try:
                        self.on_listening_state_change(True)
                        
                        # timeout=None: waits indefinitely for you to speak
                        # phrase_time_limit=4: stops recording 4 seconds after you stop speaking
                        audio = self.recognizer.listen(source, timeout=None, phrase_time_limit=4)
                        
                        logger.info("Processing audio...")
                        # en-IN is CRUCIAL for catching Indian English and Hinglish perfectly
                        text = self.recognizer.recognize_google(audio, language="en-IN")
                        
                        if text:
                            logger.info(f"Heard: {text}")
                            self.on_command(text)
                            
                    except sr.WaitTimeoutError:
                        # Normal: just means no speech was detected for a while, keep looping
                        pass
                    except sr.UnknownValueError:
                        # Couldn't understand, just ignore and keep listening
                        pass
                    except sr.RequestError as e:
                        logger.error(f"Speech recognition service error (check internet): {e}")
                    except Exception as e:
                        logger.error(f"Unexpected listening error: {e}")
                    finally:
                        self.on_listening_state_change(False)
                        
        except Exception as e:
            logger.error(f"Failed to initialize microphone: {e}")
            logger.error("Please ensure your microphone is connected and 'pyaudio' is installed.")