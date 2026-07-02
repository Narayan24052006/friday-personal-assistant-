import os

def open_clock(value=None, **kwargs):
    """Opens the macOS Clock application for alarms/timers."""
    os.system("open -a Clock")
    os.system(f"osascript -e 'display notification \"Clock launched.\" with title \"FRIDAY Core\" sound name \"Glass\"'")
    return "I have opened the Clock interface on your desktop."

def launch_dev_environment(value=None, **kwargs):
    """A custom skill to launch your coding workspace instantly."""
    os.system("open -a 'Visual Studio Code'")
    os.system("open -a 'Safari'")
    return "Development environment initialized. VS Code and Safari are standing by."