import sys
import time
import os
import wave
import subprocess

# --- AI & AUDIO IMPORTS ---
import pyaudio
import numpy as np
import torch
import mlx_whisper
from openwakeword.model import Model
import openwakeword
from brain import process_command, speak

# --- UI IMPORTS ---
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, QFrame, QGraphicsDropShadowEffect
from PyQt6.QtCore import Qt, QPoint, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QColor
from PyQt6.QtGui import QFont, QColor, QShortcut, QKeySequence

# --- CONFIGURATION ---
WAKE_WORD_MODEL = "hey_friday.onnx" 
WAKE_WORD_NAME = "hey_friday"       
SAMPLE_RATE = 16000                 
CHUNK_SIZE = 512 

# ==========================================
# 🧠 CORE ENGINE THREAD
# ==========================================
class FridayEngineThread(QThread):
    # Signals act as the "bridge" between the background brain and the UI
    update_status_signal = pyqtSignal(str, str) 
    log_message_signal = pyqtSignal(str, str)
    exit_signal = pyqtSignal() # 🟢 NEW: The Kill Signal

    def run(self):
        self.setPriority(QThread.Priority.HighestPriority)
        import asyncio
        asyncio.set_event_loop(asyncio.new_event_loop())
        self.log_message_signal.emit("SYSTEM", "Initializing FRIDAY's neural networks...")
        
        oww_model = Model(wakeword_models=[WAKE_WORD_MODEL])
        
        self.log_message_signal.emit("SYSTEM", "Loading Silero VAD & MLX Whisper...")
        vad_model, _ = torch.hub.load(repo_or_dir='snakers4/silero-vad',
                                      model='silero_vad',
                                      force_reload=False,
                                      trust_repo=True)
        
        audio = pyaudio.PyAudio()
        stream = audio.open(format=pyaudio.paInt16,
                            channels=1,
                            rate=SAMPLE_RATE,
                            input=True,
                            frames_per_buffer=CHUNK_SIZE)
        
        self.log_message_signal.emit("SYSTEM", "FRIDAY is online and listening...")
        self.update_status_signal.emit("Standby: Awaiting Wake Word", "#FF4C4C") 

        debug_counter = 0

        while True:
            audio_data = stream.read(CHUNK_SIZE, exception_on_overflow=False)
            audio_np = np.frombuffer(audio_data, dtype=np.int16)
            
            prediction = oww_model.predict(audio_np)
            current_score = prediction.get(WAKE_WORD_NAME, 0)
            
            # --- TRIGGER WAKE WORD ---
            if current_score > 0.4:  
                print(f"\n🔔 Wake word detected!")
                self.update_status_signal.emit("Listening...", "#00E676") 
                
                command_audio = []
                silence_chunks = 0
                wait_chunks = 0
                has_spoken = False 
                
                # 🟢 FIX: Increase silence patience from 1.5 seconds to 2.5 seconds
                MAX_SILENCE_CHUNKS = int((2.5 * SAMPLE_RATE) / CHUNK_SIZE) 
                MAX_WAIT_CHUNKS = int((5.0 * SAMPLE_RATE) / CHUNK_SIZE)    
                
                while True:
                    chunk = stream.read(CHUNK_SIZE, exception_on_overflow=False)
                    command_audio.append(chunk)
                    
                    chunk_np = np.frombuffer(chunk, dtype=np.int16).astype(np.float32) / 32768.0
                    chunk_tensor = torch.from_numpy(chunk_np)
                    speech_prob = vad_model(chunk_tensor, SAMPLE_RATE).item()
                    
                    # 🟢 FIX: Lower the speech threshold from 0.3 to 0.2 so she catches quieter words
                    if speech_prob > 0.2: 
                        has_spoken = True
                        silence_chunks = 0 
                    elif has_spoken:
                        silence_chunks += 1
                        
                    wait_chunks += 1
                    
                    if has_spoken and silence_chunks >= MAX_SILENCE_CHUNKS:
                        break
                    
                    if not has_spoken and wait_chunks >= MAX_WAIT_CHUNKS:
                        break
                
                stream.stop_stream()
                
                # --- Transcription & AI Phase ---
                if has_spoken:
                    self.update_status_signal.emit("Processing Intent...", "#00D4FF") 
                    
                    temp_file = "temp_command.wav"
                    with wave.open(temp_file, 'wb') as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(audio.get_sample_size(pyaudio.paInt16))
                        wf.setframerate(SAMPLE_RATE)
                        wf.writeframes(b''.join(command_audio))
                        
                    result = mlx_whisper.transcribe(temp_file, path_or_hf_repo="mlx-community/whisper-base.en-mlx")
                    command_text = result["text"].strip()
                    
                    self.log_message_signal.emit("USER", command_text)
                    os.remove(temp_file)
                    
                    # 🟢 NEW: The Graceful Shutdown Protocol
                    # If you say anything containing "exit" or "shut down"
                    clean_command = command_text.lower().replace(".", "").replace("!", "")
                    if "exit" in clean_command or "shut down" in clean_command:
                        self.update_status_signal.emit("Shutting Down...", "#FF4C4C")
                        self.log_message_signal.emit("SYSTEM", "Initiating shutdown sequence.")
                        speak("Shutting down systems. Goodbye, Boss.")
                        
                        # 1. Clean up the physical microphone memory
                        stream.close()
                        audio.terminate()
                        
                        # 2. Tell the UI to close itself
                        self.exit_signal.emit()
                        
                        # 3. Break the infinite loop to kill the background thread
                        break
                    
                    # Send to Brain & Execute normally if not exiting
                    elif command_text:
                        try:
                            print_text, speak_text = process_command(command_text)
                            self.log_message_signal.emit("FRIDAY", print_text)
                            speak(speak_text)
                        except Exception as e:
                            # Catch the error, print it to terminal for debugging, and tell the UI
                            print(f"\n❌ FATAL THREAD ERROR: {e}")
                            self.log_message_signal.emit("SYSTEM", f"Neural Net Error: {str(e)}")
                            speak("I encountered a connection error with my deep reasoning network.")
                
                # Reset and go back to sleep (if we didn't break)
                oww_model.reset()
                stream.start_stream()
                self.update_status_signal.emit("Standby: Awaiting Wake Word", "#FF4C4C")


# ==========================================
# 🖥️ THE HOLOGRAPHIC HUD (The Visuals)
# ==========================================
class FridayHUD(QWidget):
    def __init__(self):
        super().__init__()
        
        self.current_status_color = "#FF4C4C" 
        self.is_dim = False
        self.oldPos = self.pos()
        
        self.init_ui()
        
        self.pulse_timer = QTimer(self)
        self.pulse_timer.timeout.connect(self.pulse_status)
        self.pulse_timer.start(800) 
        exit_shortcut = QShortcut(QKeySequence("Esc"), self)
        exit_shortcut.activated.connect(self.close)

    def init_ui(self):
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(550, 800) 

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.container = QFrame(self)
        self.container.setStyleSheet("""
            QFrame {
                background-color: rgba(10, 12, 18, 230); 
                border: 1px solid rgba(0, 212, 255, 150); 
                border-radius: 12px;
            }
        """)
        
        glow = QGraphicsDropShadowEffect(self)
        glow.setOffset(0, 0)
        glow.setBlurRadius(20)
        glow.setColor(QColor(0, 212, 255, 100))
        self.container.setGraphicsEffect(glow)

        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(25, 25, 25, 25)
        
        header_layout = QHBoxLayout()
        
        self.title_label = QLabel("FRIDAY // SYSTEM HUD")
        self.title_label.setFont(QFont("Menlo", 15, QFont.Weight.Bold)) 
        self.title_label.setStyleSheet("color: #FFFFFF; border: none; background: transparent; letter-spacing: 2px;")
        
        self.status_indicator = QLabel("● Standby: Awaiting Wake Word")
        self.status_indicator.setFont(QFont("Menlo", 12, QFont.Weight.Bold))
        self.status_indicator.setStyleSheet(f"color: {self.current_status_color}; border: none; background: transparent;")
        self.status_indicator.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        header_layout.addWidget(self.title_label)
        header_layout.addWidget(self.status_indicator)
        
        self.chat_box = QTextEdit()
        self.chat_box.setReadOnly(True)
        self.chat_box.setFont(QFont("Menlo", 13))
        self.chat_box.setStyleSheet("""
            QTextEdit {
                background-color: transparent;
                color: #E0E0E0;
                border: none;
                margin-top: 20px;
            }
            QScrollBar:vertical {
                width: 0px;
                background: transparent;
            }
        """)

        container_layout.addLayout(header_layout)
        container_layout.addWidget(self.chat_box)
        main_layout.addWidget(self.container)

        self.start_engine()

    def pulse_status(self):
        if self.is_dim:
            self.status_indicator.setStyleSheet(f"color: {self.current_status_color}; border: none; background: transparent;")
        else:
            self.status_indicator.setStyleSheet(f"color: {self.current_status_color}; border: none; background: transparent; opacity: 0.5;")
        self.is_dim = not self.is_dim

    def start_engine(self):
        """Instantiates and binds the operational hardware thread to the HUD slots."""
        self.engine_thread = FridayEngineThread()
        self.engine_thread.update_status_signal.connect(self.update_status)
        self.engine_thread.log_message_signal.connect(self.log_message)
        
        # 🟢 NEW: When the thread emits the exit signal, close the application
        self.engine_thread.exit_signal.connect(self.close) 
        
        self.engine_thread.start()

    def update_status(self, text, hex_color):
        self.current_status_color = hex_color 
        self.status_indicator.setText(f"● {text}")
        self.status_indicator.setStyleSheet(f"color: {hex_color}; border: none; background: transparent;")

    def log_message(self, sender, message):
        if sender == "USER":
            color = "#00E676" 
        elif sender == "FRIDAY":
            color = "#00D4FF" 
        else:
            color = "#FFD700" 

        html_message = f'<b style="color:{color}; letter-spacing: 1px;">[{sender}]</b><br/><span style="color:rgba(224, 224, 224, 0.9); line-height: 1.5;">{message}</span><br/><br/>'
        self.chat_box.append(html_message)
        
        scrollbar = self.chat_box.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.oldPos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            delta = QPoint(event.globalPosition().toPoint() - self.oldPos)
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self.oldPos = event.globalPosition().toPoint()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    hud = FridayHUD()
    hud.show()
    sys.exit(app.exec())