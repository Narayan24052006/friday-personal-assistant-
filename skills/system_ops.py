import os
import subprocess
import re

def toggle_theme(value=None, **kwargs):
    """Toggles macOS between Dark Mode and Light Mode."""
    apple_script = 'tell application "System Events" to tell appearance preferences to set dark mode to not dark mode'
    os.system(f"osascript -e '{apple_script}'")
    return "I have toggled the system interface theme."

def check_battery(value=None, **kwargs):
    """Reads the physical battery sensor on the MacBook."""
    try:
        # Run the native macOS power management tool
        result = subprocess.check_output(["pmset", "-g", "batt"]).decode("utf-8")
        
        # Use regex to find the battery percentage in the terminal output
        match = re.search(r'(\d+)%', result)
        if match:
            percent = match.group(1)
            # Check if it's currently charging
            charging_status = "and charging" if "AC Power" in result else "and discharging"
            return f"The system battery is currently at {percent} percent {charging_status}."
        
        return "I am having trouble reading the battery sensor data."
    except Exception as e:
        return f"Battery diagnostic failed: {e}"