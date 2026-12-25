from typing import Dict, List, Optional

MAX_HISTORY_MESSAGES = 6


class ConversationMemory:
    def __init__(self):
        self._store: Dict[str, List[Dict]] = {}

    def add_message(self, conversation_id: str, role: str, content: str) -> None:
        self._store.setdefault(conversation_id, []).append({"role": role, "content": content})

    def get_history(self, conversation_id: str) -> List[Dict]:
        return self._store.get(conversation_id, [])[-MAX_HISTORY_MESSAGES:]

    def reset(self, conversation_id: str) -> bool:
        if conversation_id in self._store:
            del self._store[conversation_id]
            return True
        return False

    def reformulate_query(self, conversation_id: str, question: str) -> str:
        history = self.get_history(conversation_id)
        if not history:
            return question
        parts = []
        for msg in history[-4:]:  # last 2 Q&A pairs
            label = "Customer" if msg["role"] == "user" else "Support"
            parts.append(f"{label}: {msg['content']}")
        parts.append(f"Customer: {question}")
        return "\n".join(parts)


_memory: Optional[ConversationMemory] = None


def get_memory() -> ConversationMemory:
    global _memory
    if _memory is None:
        _memory = ConversationMemory()
    return _memory
