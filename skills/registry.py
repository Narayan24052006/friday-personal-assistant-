from skills.media_controls import set_volume, set_brightness
from skills.workspace_setup import open_clock, launch_dev_environment
# 🟢 NEW IMPORTS
from skills.system_ops import toggle_theme, check_battery
from skills.web_browser import search_web

SKILL_MAP = {
    "set_volume": set_volume,
    "set_brightness": set_brightness,
    "open_clock": open_clock,
    "launch_dev_environment": launch_dev_environment,
    "toggle_theme": toggle_theme,
    "check_battery": check_battery,
    "search_web": search_web
}

def execute_skill(action_name, value=None):
    action_name = action_name.lower()
    if action_name in SKILL_MAP:
        return SKILL_MAP[action_name](value=value)
    else:
        return f"Sir, I do not have a registered protocol for the action: {action_name}."