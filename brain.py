import os
import json
import requests
import warnings
import subprocess
from dotenv import load_dotenv

warnings.filterwarnings("ignore", category=FutureWarning)

from groq import Groq
from google import genai
from skills.registry import execute_skill
load_dotenv()

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY")) 

# 🧠 GLOBAL MEMORY STORAGE
CONVERSATION_HISTORY = []
MAX_HISTORY = 5 

# 🗣️ THE MOUTH: Native macOS Speech Synthesizer
def speak(text):
    """Uses macOS native default text-to-speech."""
    # Strip double/single quotes to prevent shell injection errors
    clean_text = text.replace('"', '').replace("'", "")
    
    # FIX 1: Removed '-v Samantha' to use the default Mac system voice
    subprocess.run(["say", clean_text])

ROUTER_PROMPT = """
You are FRIDAY's intent router. Analyze the user's input and output strictly in JSON format.
You are provided with a brief history of the recent conversation context to understand pronouns.
Do not include any conversational text. Only output the JSON object.

Possible Intents:
1. "SYSTEM_ACTION": For manipulating the computer. 
   CRITICAL: The 'action' parameter MUST be exactly one of these strings: 
   ['set_volume', 'set_brightness', 'open_clock', 'launch_dev_environment', 'toggle_theme', 'check_battery', 'search_web'].
   - If a number is provided (e.g., 50% volume), extract it into the 'value' parameter.
   - If the user asks to search the web, extract their exact search topic into the 'value' parameter.
2. "CONVERSATION": For quick casual chats, basic greetings, or simple yes/no confirmations.
3. "DEEP_REASONING": For heavy coding tasks, architectural planning, AI/ML concepts, or any academic/technical explanations.

Format your output exactly like this:
{"intent": "INTENT_NAME", "response": "Your quick conversational reply to be spoken aloud.", "params": {"action": "set_volume", "value": 50}}
"""

def check_internet():
    try:
        requests.get("https://1.1.1.1", timeout=2)
        return True
    except requests.ConnectionError:
        return False

def fallback_to_ollama(user_text):
    print("   🔋 Engaging local Phi-3 fallback...")
    url = "http://localhost:11434/api/generate"
    payload = {
        "model": "phi3",
        "prompt": f"{ROUTER_PROMPT}\n\nUser input: {user_text}",
        "stream": False,
        "format": "json" 
    }
    try:
        response = requests.post(url, json=payload, timeout=10)
        return response.json().get("response", "{}")
    except Exception as e:
        return json.dumps({"intent": "CONVERSATION", "response": "Sir, my local neural network server is currently offline."})

def call_gemini(user_text, max_retries=3):
    import time # Ensure time is imported for the retry delay
    print("   🌌 Routing to Gemini Flash for heavy lifting with full memory context...")
    memory_context = "Recent conversation history for context:\n"
    for turn in CONVERSATION_HISTORY:
        memory_context += f"{turn['role'].upper()}: {turn['content']}\n"
    memory_context += f"USER: {user_text}\n"

    # 🟢 NEW: The Auto-Retry Loop
    for attempt in range(max_retries):
        try:
            response = gemini_client.models.generate_content(
                model='gemini-3.5-flash', 
                contents=f"You are FRIDAY, an advanced AI assistant. Help the user with this complex query using the context provided:\n\n{memory_context}"
            )
            return response.text
        
        except Exception as e:
            error_str = str(e)
            # If it is a 503 server error, and we have retries left, try again
            if "503" in error_str and attempt < max_retries - 1:
                wait_time = 2 ** attempt  # Waits 1 sec, then 2 sec
                print(f"   ⚠️ Server overloaded (503). Retrying in {wait_time}s... (Attempt {attempt + 1} of {max_retries})")
                time.sleep(wait_time)
            else:
                # If it's a different error, or we are out of retries, pass the crash to the UI
                raise e

def process_command(user_text):
    global CONVERSATION_HISTORY
    print(f"\n🧠 Processing: '{user_text}'")
    is_online = check_internet()

    router_messages = [{"role": "system", "content": ROUTER_PROMPT}]
    for turn in CONVERSATION_HISTORY[-3:]:  
        router_messages.append({"role": "user" if turn["role"] == "user" else "assistant", "content": turn["content"]})
    router_messages.append({"role": "user", "content": user_text})

    if is_online:
        try:
            print("   ⚡ Calling Primary Router (Groq/Llama-3.1)...")
            completion = groq_client.chat.completions.create(
                model="llama-3.1-8b-instant", 
                messages=router_messages,
                temperature=0.0, 
                response_format={"type": "json_object"}
            )
            json_string = completion.choices[0].message.content
        except Exception as e:
            print(f"   ⚠️ Groq API failed: {e}")
            json_string = fallback_to_ollama(user_text)
    else:
        print("   📴 Offline detected.")
        json_string = fallback_to_ollama(user_text)

    try:
        parsed_data = json.loads(json_string)
        intent = parsed_data.get("intent", "CONVERSATION")
        reply_text = parsed_data.get('response', '')
        if not reply_text and intent == "CONVERSATION":
             reply_text = "Understood."
             parsed_data['response'] = reply_text
    except json.JSONDecodeError:
        print("   ❌ Error: Router hallucinated non-JSON data.")
        parsed_data = {"intent": "CONVERSATION", "response": "I had a routing error. Could you repeat that?"}
        intent = "CONVERSATION"

    print(f"   🎯 Intent Decided: {intent}")

    # --- FIX 2: DUAL CHANNEL OUTPUT ENGINE ---
    # We now return a tuple: (text_to_print, text_to_speak)
    
    if intent == "DEEP_REASONING":
        final_response = call_gemini(user_text)
        CONVERSATION_HISTORY.append({"role": "user", "content": user_text})
        CONVERSATION_HISTORY.append({"role": "friday", "content": final_response})
        # 🔇 Silent Gemini Mode: Print the essay, but speak a short confirmation.
        return final_response, "I've pulled up that analysis for you."
        
    elif intent == "SYSTEM_ACTION":
        action = parsed_data.get('params', {}).get('action', 'unknown').lower()
        value = parsed_data.get('params', {}).get('value', None)
        
        print(f"   ⚙️ Routing hardware action: {action} | Extracted Value: {value}")
        
        # 🟢 NEW: Pass the variables directly into the pluggable skill registry!
        execution_result = execute_skill(action, value)
        
        # Log it to memory and return the result to the UI
        CONVERSATION_HISTORY.append({"role": "user", "content": user_text})
        CONVERSATION_HISTORY.append({"role": "friday", "content": execution_result})
        
        return execution_result, execution_result
            
    else:
        final_response = parsed_data.get('response')
        CONVERSATION_HISTORY.append({"role": "user", "content": user_text})
        CONVERSATION_HISTORY.append({"role": "friday", "content": final_response})
        
        return final_response, final_response

    # Enforce rolling history bounds
    if len(CONVERSATION_HISTORY) > MAX_HISTORY * 2:
        CONVERSATION_HISTORY = CONVERSATION_HISTORY[-MAX_HISTORY * 2:]

if __name__ == "__main__":
    print("🟢 FRIDAY Brain Module Online. Type a command to test routing (or 'exit').")
    
    speak("Systems online.")
    
    while True:
        test_input = input("\n🗣️ You: ")
        if test_input.lower() == 'exit':
            break
        
        # Unpack the two channels: what to print, and what to speak
        print_text, speak_text = process_command(test_input)
        print(f"\n🤖 FRIDAY:\n{print_text}")
        speak(speak_text)