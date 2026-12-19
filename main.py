"""OVARO LITE AI - thin CLI adapter.

Application-layer adapter only: I/O and process lifecycle.
Core behavior lives in core.orchestrator.Orchestrator.
"""

from core.orchestrator import Orchestrator


def main():
    orchestrator = Orchestrator()
    print("OVARO LITE AI — CORE v0.4")
    print("Type 'Hey Ovaro' to wake up.")
    print("Type 'sleep' to sleep or 'exit' to close.")
    print("--------------------------------")

    while True:
        try:
            text = input("YOU: ")
        except (KeyboardInterrupt, EOFError):
            print("\nOVARO: Prototype closed.")
            break

        response = orchestrator.handle_text(text)

        if response.text:
            print("OVARO:", response.text)

        if response.should_exit:
            break


if __name__ == "__main__":
    main()
