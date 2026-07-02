import os
import subprocess

def set_volume(value=None, **kwargs):
    """Dynamically adjusts system output volume via AppleScript."""
    if value is None:
        return "I need a specific volume level to execute that command."
    try:
        vol_level = max(0, min(100, int(value))) 
        os.system(f"osascript -e 'set volume output volume {vol_level}'")
        return f"Volume set to {vol_level}%."
    except ValueError:
        return "There was an error parsing the volume integer."

def set_brightness(value=None, **kwargs):
    """Simulates keystrokes to safely adjust M1 display brightness."""
    if value is None:
        return "I need a specific brightness percentage."
    try:
        target_pct = max(0, min(100, int(value)))
        steps = int(round(target_pct / 6.25))
        
        apple_script = f'''
        tell application "System Events"
            repeat 16 times
                key code 145
                delay 0.02
            end repeat
            repeat {steps} times
                key code 144
                delay 0.02
            end repeat
        end tell
        '''
        # Run asynchronously so it doesn't freeze the AI thread
        subprocess.Popen(["osascript", "-e", apple_script])
        return f"Brightness calibrated to {target_pct}%."
    except Exception as e:
        return f"Hardware error encountered: {e}"