class ShortTermMemory:
    def __init__(self, max_messages=100000):
        self.messages = []
        self.max_messages = max_messages

    def add(self, role: str, content: str):
        self.messages.append({"role": role, "content": content})
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages:]

    def get_context(self) -> str:
        return "\n".join([f"{m['role']}: {m['content']}" for m in self.messages])

    def clear(self):
        self.messages = []

    def get_messages_for_api(self, system_prompt: str):
        msgs = [{"role": "system", "content": system_prompt}]
        for m in self.messages:
            msgs.append({"role": m["role"], "content": m["content"]})
        return msgs
