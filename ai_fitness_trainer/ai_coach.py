import time
import queue
import threading

class AICoach:
    def __init__(self):
        self.msg_queue = queue.Queue()
        self.last_spoken = {}  # Keep track of when messages/categories were last spoken
        self.lock = threading.Lock()
        
        # Start Voice thread
        self.voice_thread = threading.Thread(target=self._voice_worker, daemon=True)
        self.voice_thread.start()
        
        # Speech recognition thread (optional feature)
        self.speech_thread = None
        self.voice_command_callback = None
        
    def speak(self, text, category="general", min_interval=3.5):
        """
        Queues text for speaking. Uses time checking to prevent repeating 
        the same alert/motivation too frequently.
        """
        now = time.time()
        with self.lock:
            last_time = self.last_spoken.get(category, 0)
            if now - last_time >= min_interval:
                self.msg_queue.put(text)
                self.last_spoken[category] = now

    def speak_count(self, count):
        """
        Speak repetition count. Priority is high, interval is short.
        """
        self.speak(str(count), category="counting", min_interval=0.8)

    def _voice_worker(self):
        """
        Worker thread that processes the speech queue.
        Initializes pyttsx3 locally inside the thread to avoid COM/multithreading issues on Windows.
        """
        try:
            import pythoncom
            pythoncom.CoInitialize()
        except ImportError:
            pass

        import pyttsx3
        try:
            engine = pyttsx3.init()
            # Try setting a cleaner, smoother voice (usually voice index 1 or 0)
            voices = engine.getProperty('voices')
            if len(voices) > 1:
                # Female voice is often voice[1] on Windows SAPI5
                engine.setProperty('voice', voices[1].id)
            engine.setProperty('rate', 160)
            engine.setProperty('volume', 0.95)
        except Exception as e:
            print("Failed to initialize pyttsx3 voice engine in thread:", e)
            engine = None

        while True:
            try:
                text = self.msg_queue.get(timeout=0.5)
                if engine and text:
                    engine.say(text)
                    engine.runAndWait()
                self.msg_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print("Error in pyttsx3 speaking loop:", e)

    def start_listening(self, callback):
        """
        Starts listening for voice commands in a separate background thread.
        Callback is triggered with the recognized command string.
        """
        self.voice_command_callback = callback
        if self.speech_thread and self.speech_thread.is_alive():
            return
            
        self.speech_thread = threading.Thread(target=self._speech_worker, daemon=True)
        self.speech_thread.start()

    def _speech_worker(self):
        """
        Listens for voice commands like: 'start', 'pause', 'reset', 'squat', 'curl'.
        """
        try:
            import speech_recognition as sr
        except ImportError:
            print("SpeechRecognition is not installed. Voice command listening is disabled.")
            return

        recognizer = sr.Recognizer()
        # Calibrate energy thresholds
        recognizer.dynamic_energy_threshold = True
        
        print("Voice recognition listener started...")
        while True:
            try:
                with sr.Microphone() as source:
                    # Short calibration
                    recognizer.adjust_for_ambient_noise(source, duration=0.8)
                    # Non-blocking listen with short timeout
                    audio = recognizer.listen(source, timeout=3, phrase_time_limit=3)
                
                # Perform speech-to-text
                command = recognizer.recognize_google(audio).lower()
                print(f"Recognized voice command: '{command}'")
                
                if self.voice_command_callback:
                    self.voice_command_callback(command)
                    
            except (sr.WaitTimeoutError, sr.UnknownValueError):
                # Timeout or noise that couldn't be parsed
                continue
            except Exception as e:
                print(f"Speech recognition thread error: {e}")
                time.sleep(2)
