import random
from collections import deque


class PersonalityEngine:
    def __init__(self):
        self.recent = deque(maxlen=30)

        self.wake_replies = [
            "Yeah, Adrian?",
            "What's up?",
            "I'm here. What's going on?",
            "Yeah? Tell me.",
            "Go ahead.",
            "You called?",
            "What's happening?",
            "I'm here. What do you need?",
            "Yeah, I'm around.",
            "Tell me what's on your mind.",
            "What can I do for you?",
            "Yep? What's up?",
            "I'm listening. Go ahead.",
            "Alright, I'm here.",
            "What's the plan?",
            "Hey! What are we doing?",
            "Go on, I'm ready.",
            "Yeah? What's happening?",
            "I'm all ears.",
            "What's going on, Adrian?",
            "Right here. Tell me.",
            "Hey, what's up?",
            "Sure, what's the matter?",
            "I'm here. Talk to me.",
            "What have you got for me?"
        ]

        self.openers = [
            "Alright,",
            "Okay,",
            "Right,",
            "Got it,",
            "Sure,",
            "Understood,",
            "Cool,",
            "Sounds good,",
            "I see,",
            "No problem,"
        ]

        self.endings = [
            "The actual Android integration isn't connected yet.",
            "I can recognize the request, but execution isn't implemented yet.",
            "That's understood. The action system still needs to be built.",
            "I haven't performed the action because that feature isn't connected.",
            "The command is recognized. The next step is Android integration.",
            "I'll need the Android control module before I can do that.",
            "That's the request. Actual execution is still under development.",
            "The command engine understands you, but cannot execute it yet.",
            "This feature is on the development roadmap.",
            "No action has been performed yet."
        ]

        self.bodies = {
            "open_app": [
                "you want to open {target}",
                "you're asking me to launch {target}",
                "the app you want is {target}",
                "you need {target} opened",
                "we're heading to {target}",
                "your requested app is {target}",
                "you want me to bring up {target}",
                "the target application is {target}",
                "you've asked for {target}",
                "the app on your mind is {target}"
            ],
            "call_contact": [
                "you want to call {target}",
                "you're asking me to contact {target}",
                "the person you want to reach is {target}",
                "you'd like to phone {target}",
                "the requested contact is {target}",
                "you want to get in touch with {target}",
                "you're trying to reach {target}",
                "the call is intended for {target}",
                "you've requested a call to {target}",
                "you want me to contact {target}"
            ],
            "web_search": [
                "you want to search for {target}",
                "you're looking for information about {target}",
                "the search topic is {target}",
                "you want to find out about {target}",
                "we're searching the web for {target}",
                "your topic is {target}",
                "you're curious about {target}",
                "you want results related to {target}",
                "the subject you're researching is {target}",
                "you want me to look up {target}"
            ]
        }

    def choose(self, options):
        available = [item for item in options if item not in self.recent]

        if not available:
            available = list(options)

        result = random.choice(available)
        self.recent.append(result)
        return result

    def wake(self):
        return self.choose(self.wake_replies)

    def reply(self, intent, target=None):
        if intent in self.bodies:
            opener = self.choose(self.openers)
            body = self.choose(self.bodies[intent]).format(
                target=target or "that"
            )
            ending = self.choose(self.endings)
            return f"{opener} {body}. {ending}"

        replies = {
            "get_time": [
                "You want to know the current time.",
                "Checking the time is your request.",
                "You're asking what time it is.",
                "Let's get the current time.",
                "Time check. That's what you need."
            ],
            "get_battery": [
                "You want to check your battery level.",
                "Let's check how much battery you've got.",
                "You're asking about your battery status.",
                "Battery information is what you need."
            ],
            "check_internet": [
                "You want to check your internet connection.",
                "Let's see whether you're connected.",
                "You're asking about your network status.",
                "Connection status is your question."
            ],
            "unknown": [
                "I'm not sure what you mean yet. Could you explain that?",
                "I haven't learned that command yet. Try saying it another way.",
                "I didn't quite catch what you wanted.",
                "That's new to me. Can you explain what you need?",
                "I'm still learning that kind of request.",
                "Could you put that another way?",
                "I don't have a response for that command yet."
            ],
            "empty": [
                "Yeah?",
                "Go ahead.",
                "I'm here.",
                "What's next?"
            ]
        }

        return self.choose(replies.get(intent, replies["unknown"]))

    def no_question(self):
        return self.choose([
            "I didn't ask you a yes-or-no question.",
            "Wait, what are you saying yes to?",
            "I don't have a question waiting for confirmation.",
            "What are you confirming?",
            "I might be missing some context there."
        ])

# ==========================================
# OVARO GEN-Z WAKE PERSONALITY EXTENSION
# 20 openers x 10 addresses x 10 endings
# = 2,000 unique combinations
# ==========================================

import itertools

WAKE_OPENERS = [
    "Yo",
    "Ayy",
    "Oh, hey",
    "Ohh",
    "Hey hey",
    "Aight",
    "Sup",
    "Well, hello",
    "There you are",
    "Look who's here",
    "Oh, nice",
    "Yeah, I'm here",
    "Right here",
    "Yooo",
    "Haha, hey",
    "Alrighty",
    "Good timing",
    "What's happening",
    "Oh, we're back",
    "Hey, what's good"
]

WAKE_ADDRESSES = [
    "bro",
    "man",
    "buddy",
    "my guy",
    "chief",
    "mate",
    "Adrian",
    "boss",
    "fam",
    "friend"
]

WAKE_ENDINGS = [
    "what's up?",
    "what do you need?",
    "what's going on?",
    "talk to me.",
    "go ahead.",
    "what's the move?",
    "what's happening?",
    "what are we doing?",
    "what's the plan?",
    "what's on your mind?"
]


def generate_wake_pool():
    combinations = []

    for opener, address, ending in itertools.product(
        WAKE_OPENERS,
        WAKE_ADDRESSES,
        WAKE_ENDINGS
    ):
        combinations.append(
            f"{opener}, {address} — {ending}"
        )

    return combinations


def unique_wake(self):
    if not hasattr(self, "wake_pool"):
        self.wake_pool = generate_wake_pool()

    if not self.wake_pool:
        self.wake_pool = generate_wake_pool()

    response = random.choice(self.wake_pool)
    self.wake_pool.remove(response)

    return response


PersonalityEngine.wake = unique_wake
