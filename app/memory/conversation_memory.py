class ConversationMemory:
    """
    Lightweight conversation memory for RAG-aware follow-ups
    """

    def __init__(self):
        self.reset()

    def reset(self):
        self.last_question = None
        self.last_route = None
        self.last_chunks = []
        self.last_answer = None
        self.last_citations = []

    def store(
        self,
        question: str,
        route: str,
        chunks: list,
        answer: str,
        citations: list
    ):
        self.last_question = question
        self.last_route = route
        self.last_chunks = chunks
        self.last_answer = answer
        self.last_citations = citations

    def has_context(self) -> bool:
        return bool(self.last_chunks)

    def is_followup(self, question: str) -> bool:
        followup_triggers = [
            "explain",
            "that",
            "this",
            "more",
            "which page",
            "where",
            "mentioned",
            "previous",
            "above"
        ]

        q = question.lower()
        return any(trigger in q for trigger in followup_triggers)
