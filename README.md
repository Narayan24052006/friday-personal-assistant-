# FRIDAY 🤖 // macOS AI Assistant

FRIDAY is an advanced, open-source AI assistant designed exclusively for macOS. It features a holographic, floating HUD, real-time voice recognition using MLX Whisper, and a modular skill architecture. By integrating dual LLM routing with direct AppleScript hardware manipulation, FRIDAY offers seamless, hands-free control over your development environment and system operations.

![FRIDAY HUD](https://img.shields.io/badge/UI-PyQt6-blue) ![Platform](https://img.shields.io/badge/Platform-macOS-lightgrey) ![Architecture](https://img.shields.io/badge/Architecture-Modular-success)

## ✨ Key Features

* **Holographic Glass HUD:** A custom, borderless PyQt6 interface with true neon-glow graphics, transparent backgrounds, and smooth threading animations that float above your workspaces.
* **Always-On Hearing:** Powered by `OpenWakeWord` and `Silero VAD`, running on an isolated high-priority background thread for zero-latency wake word detection.
* **Apple MLX Whisper Transcription:** Hyper-fast, local speech-to-text optimized specifically for Apple Silicon unified memory.
* **Dual-LLM Intent Routing:**
  * **Fast Channel (Groq/Llama-3.1):** Instantly parses intents, handles casual conversation, and routes system actions with near-zero latency.
  * **Deep Reasoning (Google Gemini Flash):** Automatically takes over for complex coding tasks, architectural planning, and academic explanations.
* **Modular Skills Directory:** A pluggable `skills/` architecture allowing FRIDAY to safely mutate macOS hardware via AppleScript without bloating the core AI brain.

## 🛠️ Included Capabilities (Phase 5)

* **System Control:** Adjust volume and display brightness smoothly.
* **Environment Management:** Toggle Dark/Light mode instantly.
* **Diagnostics:** Check live battery percentage and charging status.
* **Workspace Automation:** Launch IDEs (VS Code), Safari, and Clock apps.
* **Web Integration:** Dynamically parse queries and search the web via the default browser.

---

## 💻 System Requirements

* **OS:** macOS (Ventura or Sonoma recommended).
* **Hardware:** Apple Silicon (M1/M2/M3) highly recommended for MLX Whisper hardware acceleration.
* **Python:** Python 3.9+ 

## 🚀 Installation & Setup

**1. Clone the repository**
```bash
git clone [https://github.com/Narayan24052006/friday-personal-assistant-.git](https://github.com/Narayan24052006/friday-personal-assistant-.git)
cd friday-personal-assistant-

2. Create and activate a virtual environment

Bash
python3 -m venv friday_env
source friday_env/bin/activate
3. Install dependencies

Bash
pip install -r requirements.txt
4. Configure API Keys
Create a .env file in the root directory and add your API keys:

Code snippet
GROQ_API_KEY=your_groq_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
5. Boot the System
Launch the visual interface and background engines:

Bash
python3 ui.py
