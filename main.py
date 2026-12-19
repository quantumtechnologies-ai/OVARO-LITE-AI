from core.intent.engine import understand
from core.scheduler.session import SessionManager
from core.conversation.context import ConversationContext
from core.conversation.personality import PersonalityEngine

WAKE_PHRASE = "hey ovaro"

session = SessionManager(timeout=300)
context = ConversationContext()
personality = PersonalityEngine()


def process(text):
    text = text.strip()

    if session.check_timeout():
        context.clear()
        print("OVARO: Back to sleep mode.")

    if not session.active:
        if text.lower() == WAKE_PHRASE:
            session.wake()
            return personality.wake()
        return None

    if text.lower() in ("sleep", "go to sleep"):
        session.sleep()
        context.clear()
        return "Alright, I'll go quiet until you call me again."

    if text.lower() == "exit":
        session.sleep()
        context.clear()
        return "Closing the prototype. See you."

    session.touch()

    if text.lower().startswith("ovaro "):
        text = text[6:].strip()

    follow_up = context.resolve(text)

    if follow_up:
        if follow_up["answer"] == "no_question":
            return personality.no_question()

        if follow_up["answer"] == "yes":
            return (
                "You confirmed the request, but actual execution "
                "is not implemented yet."
            )

        return personality.choose([
            "Alright, cancelled.",
            "No problem. I'll leave that alone.",
            "Okay, we're not doing that.",
            "Got it. Request cancelled."
        ])

    result = understand(text)
    return personality.reply(result["intent"], result["target"])


def main():
    print("OVARO LITE AI — CORE v0.3")
    print("Type 'Hey Ovaro' to wake up.")
    print("Type 'sleep' to sleep or 'exit' to close.")
    print("--------------------------------")

    while True:
        try:
            text = input("YOU: ")
        except (KeyboardInterrupt, EOFError):
            print("\nOVARO: Prototype closed.")
            break

        response = process(text)

        if response:
            print("OVARO:", response)

        if text.strip().lower() == "exit":
            break


if __name__ == "__main__":
    main()
