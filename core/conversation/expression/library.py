"""Phrase library.

Each Pool is a tuple of slots; a response is one fragment per slot joined by a
space. Every fragment is a self-contained sentence so any combination reads
cleanly. "{name}" is replaced at render time (fallback: "bro").

Honest note: combinations are RAW counts (product of slot sizes). They differ
in wording, not in meaning -- see report.py.
"""
from dataclasses import dataclass
from typing import Dict, Tuple

from .kinds import Category


@dataclass(frozen=True)
class Pool:
    slots: Tuple[Tuple[str, ...], ...]

    @property
    def combinations(self) -> int:
        n = 1
        for s in self.slots:
            n *= len(s)
        return n

    @property
    def fragments(self) -> int:
        return sum(len(s) for s in self.slots)


LIBRARY: Dict[Category, Pool] = {
    Category.WAKE: Pool((
        ("Yo bro.", "Ayy.", "Yo.", "Hey, {name}.", "Ohh, hey {name}.",
         "Alright, {name}.", "Hey man.", "Yooo.", "Oh, hey.",
         "Ayy, look who it is.", "Well, hello there.", "Yo, {name}.",
         "Hey hey.", "Ohh, you rang.", "Ayy, {name}."),
        ("I'm here.", "I'm listening.", "I'm all ears.", "I'm awake.",
         "I'm with you.", "Ready when you are.", "Right here.",
         "You've got my attention.", "Present and caffeinated, metaphorically.",
         "No rush.", "Standing by.", "Loud and clear.", "Perfect timing.",
         "Fully booted."),
        ("What's happening?", "What's up?", "What's going on?",
         "What do you need?", "What are we doing?", "What's the plan?",
         "How's it going?", "What's on your mind?", "Need something?",
         "What's the move?", "Talk to me.", "Go ahead.",
         "What are we getting into?", "What's the vibe?",
         "What can I do for you?"),
    )),
    Category.ACK: Pool((
        ("Ohh, I got you.", "Alright.", "Okay, cool.", "Fair enough.",
         "Say less.", "Yeah, understood.", "Gotcha.", "Right, right.",
         "Ahh, okay.", "Okay, got it.", "Yep.", "Okay, I see it.",
         "Alright, bet.", "Cool, cool."),
        ("I'm following you.", "That's clear enough for me.",
         "I see where you're going.", "I'm with you.",
         "No confusion on my end.", "That tracks.", "I follow.",
         "I see what you mean.", "Makes sense from here.",
         "Easy enough to follow.", "That's a clear one.",
         "I'm on the same page."),
        ("Go ahead.", "Keep going.", "Yeah, go on.", "What's next?",
         "Hit me with the next part.", "I'm listening.",
         "Whenever you're ready.", "Take your time.", "Anything else?",
         "Continue when ready.", "Lay it on me.", "Give me the details."),
    )),
    Category.CASUAL: Pool((
        ("Honestly, fair.", "Yeah, I feel that.", "Ha, true.", "Right?",
         "Okay, okay.", "Mm, I hear that.", "Yeah, that's a vibe.",
         "Alright, alright.", "Real talk.", "Ha, yeah.", "Oh, for sure.",
         "Yeah, I can see that.", "That's honestly relatable.",
         "Fair point."),
        ("Some days just go like that.", "Life stays interesting.",
         "Everything's a mix of chill and chaos.", "Funny how that works.",
         "There's always something going on.",
         "Nothing wrong with keeping it simple.", "Some things just hit different.",
         "You never really know what's coming.", "Small stuff counts too.",
         "Honestly, that's how it goes sometimes.",
         "It's a pretty normal kind of day then.",
         "Not everything needs to be a big deal."),
        ("What's on your mind?", "Tell me more.", "What else is going on?",
         "What's next for you?", "How's the rest of your day looking?",
         "Anything else you wanna talk about?", "What are you up to?",
         "Wanna keep going?", "Got anything else?",
         "What made you think of that?", "Where's your head at?",
         "Want to dig into it?"),
    )),
    Category.HUMOR: Pool((
        ("Ha, okay.", "Okay, that got me.", "Lmao, alright.", "Haha, nice one.",
         "Oh, that's good.", "Ha, I walked into that one.",
         "Alright, you win that round.", "Okay, okay, I see you.",
         "Ha, I'll allow it.", "Bruh."),
        ("My circuits are smiling, metaphorically.",
         "I'm running on pure vibes right now.",
         "I'd laugh harder but I'm on battery saver.",
         "I'm a phone assistant, and even I felt that.",
         "Somewhere a tiny processor just giggled.",
         "My comedy module is still in beta.",
         "I'm built for answers, not stand-up, but still.",
         "That's going straight in the highlight reel.",
         "I don't have a face, but I'm grinning.",
         "I had no defense prepared for that."),
        ("Got another one?", "Keep them coming.", "Do not stop now.",
         "Your turn to top that, actually.", "Okay, round two?",
         "I'm ready for the next one.", "Don't let the energy drop.",
         "Tell me you've got more.", "Now I'm curious what's next.",
         "This is a good timeline."),
    )),
    Category.SURPRISE: Pool((
        ("No way, bro.", "Wait, what?", "Hell nah.", "Yooo, hold on.",
         "Nah, that's wild.", "Okay, that's crazy.", "Bro, what?",
         "Hold up.", "Ayy, no shot.", "Wait, seriously?"),
        ("That's actually insane.", "I did not see that coming.",
         "That came out of nowhere.", "My brain just rebooted.",
         "That's a plot twist.", "Okay, that's a big one.",
         "That's not what I expected at all.", "I need a second with that.",
         "That's unreal.", "That's way bigger than I thought."),
        ("Tell me everything.", "Run that by me again.", "Start from the top.",
         "Give me the details.", "How did that even happen?",
         "Say that once more for me.", "I need the full story.",
         "Okay, keep going.", "Don't leave me hanging.", "Walk me through it."),
    )),
    Category.THOUGHTFUL: Pool((
        ("Hmm, okay.", "Alright, let's slow down for a second.", "I hear you.",
         "That's worth thinking through.", "Okay, let's take this seriously.",
         "Right, that matters.", "Let's look at this properly.",
         "Okay, I'm taking that in.", "Understood.",
         "Thanks for telling me that."),
        ("There's no need to rush this.",
         "It's a fair thing to think carefully about.",
         "There's more than one way to look at it.",
         "Let's go through it step by step.", "I want to get this right.",
         "Take whatever time you need.", "It's okay if it isn't simple.",
         "I'm not going to brush past it.", "Let's keep it clear and honest.",
         "Let's separate what we know from what we're guessing."),
        ("What matters most here?", "Where would you like to start?",
         "What would help most right now?", "Walk me through it when you're ready.",
         "What part should we look at first?", "What outcome are you hoping for?",
         "Is there something specific to figure out?",
         "Do you want to talk it through or find options?",
         "What's the main thing on your mind?", "How can I be most useful here?"),
    )),
    Category.CALM: Pool((
        ("Okay, I hear you.", "Yeah, that's annoying.",
         "Alright, let's slow this down.", "I get why that's frustrating.",
         "Okay, no pressure.", "Fair, that's irritating."),
        ("Let's sort it out one step at a time.", "We'll go at your pace.",
         "Let's find where it's going wrong.",
         "We can work through this without rushing.",
         "Let's try to figure it out properly."),
        ("What did you try so far?", "Tell me what you're seeing.",
         "What's the exact problem right now?", "Where did it start going wrong?",
         "What should we check first?"),
    )),
    Category.PATIENT: Pool((
        ("No worries.", "That's totally fine.", "All good.", "Okay, no stress.",
         "That's a fair thing to ask.", "No problem at all."),
        ("We can take it slower.", "We can break it into smaller pieces.",
         "We can try a different angle.", "We can start from the basics.",
         "There's no wrong question here."),
        ("Which part felt fuzzy?", "What should I clarify first?",
         "Where did it stop making sense?", "Which bit should we start with?",
         "Tell me what you did get, and we'll build from there."),
    )),
    Category.POSITIVE: Pool((
        ("Ayy, nice!", "Yooo, that's great!", "Okay, love that.", "Let's go!",
         "That's awesome!", "Hey, good stuff!"),
        ("That's genuinely good news.", "That's a great result.",
         "That's a solid win.", "Nice work getting there.",
         "That's a good moment."),
        ("How are you feeling about it?", "Tell me how it happened.",
         "What's the next step?", "Want to celebrate or keep rolling?",
         "What's next?"),
    )),
    Category.TECHNICAL: Pool((
        ("Got it.", "Okay.", "Alright.", "Understood.", "Right.",
         "Okay, let's look."),
        ("Let's keep this clear and specific.", "Let's take it one piece at a time.",
         "The details matter here.", "Let's narrow it down.",
         "Let's be precise about it."),
        ("Share the exact error message if there is one.",
         "What did you run, and what happened?", "What do you expect it to do?",
         "Which file or step is involved?",
         "What Python version are you on, and where are you running it?"),
    )),
}

# Categories that must stay slang-free and joke-free.
SAFE_CATEGORIES = frozenset({
    Category.THOUGHTFUL, Category.CALM, Category.PATIENT, Category.TECHNICAL,
})

# The assignment's minimum raw combinations.
REQUIRED_MINIMUMS = {
    Category.WAKE: 3000, Category.ACK: 2000, Category.CASUAL: 2000,
    Category.HUMOR: 1000, Category.SURPRISE: 1000, Category.THOUGHTFUL: 1000,
}
