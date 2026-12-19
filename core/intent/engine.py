import re
from difflib import get_close_matches

ALIASES = {
    "physics": ["physics", "phyics", "phyichys", "phisics"],
}

def normalize_word(word):
    word = word.lower().strip(".,!?")
    for correct, variants in ALIASES.items():
        if word in variants:
            return correct
    return word


def understand(text):
    text = text.strip()
    value = text.lower().strip(" .!?")

    if not value:
        return {"intent": "empty", "target": None}

    patterns = [
        (r"^(?:open|launch)\s+(.+)$", "open_app"),
        (r"^(?:call|phone)\s+(.+)$", "call_contact"),
        (r"^(?:search|google)\s+(?:for\s+)?(.+)$", "web_search"),
    ]

    for pattern, intent in patterns:
        match = re.match(pattern, value)
        if match:
            target = match.group(1).strip()
            if intent == "web_search":
                target = " ".join(normalize_word(w) for w in target.split())
            return {"intent": intent, "target": target}

    time_phrases = {
        "what time is it", "what is the time",
        "tell me the time", "current time",
        "time please"
    }

    if value in time_phrases:
        return {"intent": "get_time", "target": None}

    if value in (
        "what is my battery", "check battery",
        "what is my battery percentage",
        "how much battery do i have"
    ):
        return {"intent": "get_battery", "target": None}

    if value in (
        "is my internet connected", "check internet",
        "do i have internet", "am i connected"
    ):
        return {"intent": "check_internet", "target": None}

    return {"intent": "unknown", "target": text}
