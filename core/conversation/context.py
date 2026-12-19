class ConversationContext:
    def __init__(self):
        self.pending_action = None

    def set_pending(self, action):
        self.pending_action = action

    def clear(self):
        self.pending_action = None

    def resolve(self, answer):
        answer = answer.lower().strip(" .!?")

        yes_words = ("yes", "yeah", "yup", "sure", "okay", "ok")
        no_words = ("no", "nope", "cancel", "don't")

        if answer not in yes_words + no_words:
            return None

        if self.pending_action is None:
            return {"answer": "no_question", "action": None}

        action = self.pending_action
        self.clear()

        if answer in yes_words:
            return {"answer": "yes", "action": action}

        return {"answer": "no", "action": action}
