# memory/session_memory.py

from collections import defaultdict
from typing import List, Dict

class SessionMemory:
    def __init__(self, max_turns: int = 5):
        self.store: Dict[str, List[dict]] = defaultdict(list)
        self.max_turns = max_turns

    def add_turn(self, session_id: str, role: str, content: str):
        self.store[session_id].append({"role": role, "content": content})
        self.store[session_id] = self.store[session_id][-self.max_turns:]

    def get_context(self, session_id: str) -> List[dict]:
        return self.store.get(session_id, [])

    def clear(self, session_id: str):
        self.store.pop(session_id, None)
