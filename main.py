import pyaudio
import numpy as np
import torch
import mlx_whisper
from openwakeword.model import Model
import openwakeword
import wave
import os
from brain import process_command, speak

# --- CONFIGURATION ---
WAKE_WORD_MODEL = "hey_friday.onnx" 
WAKE_WORD_NAME = "hey_friday"       
SAMPLE_RATE = 16000                 
CHUNK_SIZE = 512 

def main():
    print("⚙️ Initializing FRIDAY's neural networks...")
    
    # 1. Load the Wake Word Model
    oww_model = Model(wakeword_models=[WAKE_WORD_MODEL])
    
    # 2. Load Silero VAD (Voice Activity Detection)
    print("⚙️ Loading Silero VAD...")
    vad_model, _ = torch.hub.load(repo_or_dir='snakers4/silero-vad',
                                  model='silero_vad',
                                  force_reload=False,
                                  trust_repo=True)
    
    # 3. Setup the Physical Microphone Stream
    audio = pyaudio.PyAudio()
    stream = audio.open(format=pyaudio.paInt16,
                        channels=1,
                        rate=SAMPLE_RATE,
                        input=True,
                        frames_per_buffer=CHUNK_SIZE)
    
    print("\n🟢 FRIDAY is online and listening...")
    
    debug_counter = 0

    while True:
        audio_data = stream.read(CHUNK_SIZE, exception_on_overflow=False)
        audio_np = np.frombuffer(audio_data, dtype=np.int16)
        
        rms = np.sqrt(np.mean(audio_np.astype(np.float32)**2))
        
        prediction = oww_model.predict(audio_np)
        
        debug_counter += 1
        if debug_counter % 30 == 0:
            print(f"🎤 Mic Volume (RMS): {int(rms)} | Raw Predictions: {prediction}")
            debug_counter = 0
            
        current_score = prediction.get(WAKE_WORD_NAME, 0)
        
        # TRIGGER WAKE WORD
        if current_score > 0.4:  
            print(f"\n🔔 Wake word detected (Confidence: {current_score:.2f})! Listening for command...")
            
            command_audio = []
            silence_chunks = 0
            wait_chunks = 0
            has_spoken = False 
            
            MAX_SILENCE_CHUNKS = int((1.5 * SAMPLE_RATE) / CHUNK_SIZE) 
            MAX_WAIT_CHUNKS = int((5.0 * SAMPLE_RATE) / CHUNK_SIZE)    
            
            while True:
                chunk = stream.read(CHUNK_SIZE, exception_on_overflow=False)
                command_audio.append(chunk)
                
                chunk_np = np.frombuffer(chunk, dtype=np.int16).astype(np.float32) / 32768.0
                chunk_tensor = torch.from_numpy(chunk_np)
                speech_prob = vad_model(chunk_tensor, SAMPLE_RATE).item()
                
                if speech_prob > 0.3: 
                    has_spoken = True
                    silence_chunks = 0 
                elif has_spoken:
                    silence_chunks += 1
                    
                wait_chunks += 1
                
                if has_spoken and silence_chunks >= MAX_SILENCE_CHUNKS:
                    print("🛑 Silence detected. Processing command...")
                    break
                
                if not has_spoken and wait_chunks >= MAX_WAIT_CHUNKS:
                    print("⚠️ Timeout: No speech detected.")
                    break
            
            stream.stop_stream()
            
            # --- Transcription Phase ---
            if has_spoken:
                temp_file = "temp_command.wav"
                with wave.open(temp_file, 'wb') as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(audio.get_sample_size(pyaudio.paInt16))
                    wf.setframerate(SAMPLE_RATE)
                    wf.writeframes(b''.join(command_audio))
                    
                print("🧠 Transcribing via MLX Whisper...")
                result = mlx_whisper.transcribe(temp_file, path_or_hf_repo="mlx-community/whisper-base.en-mlx")
                command_text = result["text"].strip()
                
                print(f"\n🗣️ You said: '{command_text}'")
                os.remove(temp_file)
                
                # 🧠 THE STITCH: Send the audio text to the Brain, and unpack the Dual Channel!
                if command_text:
                    print_text, speak_text = process_command(command_text)
                    print(f"\n🤖 FRIDAY:\n{print_text}")
                    speak(speak_text)
            
            # 🧹 MEMORY WIPE
            oww_model.reset()
            
            # Restart the microphone stream
            stream.start_stream()
            print("\n🟢 Returning to standby mode...")

if __name__ == "__main__":
    main()