import os
import urllib.parse

def search_web(value=None, **kwargs):
    """Executes a dynamic web search based on the user's spoken query."""
    if not value:
        return "I need a specific query to search the web."
    
    # URL-encode the string (turns spaces into %20, etc.)
    safe_query = urllib.parse.quote(value)
    
    # Open the default browser to Google
    os.system(f"open 'https://www.google.com/search?q={safe_query}'")
    
    return f"I have pulled up the search results for {value}."