import json
import os
from src.utils.llm_client import llm_client

class TextAgent:
    def __init__(self):
        self.personas_dir = "config/"
        self.current_persona = {}
        self.memory_file = "config/memory.json"
        self._load_memory()

    def get_available_personas(self):
        personas = []
        if os.path.exists(self.personas_dir):
            for file in os.listdir(self.personas_dir):
                if file.endswith(".json") and file != "memory.json":
                    personas.append(file.replace(".json", ""))
        return personas

    def load_persona(self, persona_name):
        filepath = os.path.join(self.personas_dir, f"{persona_name}.json")
        try:
            with open(filepath, 'r') as f:
                self.current_persona = json.load(f)
            return True
        except Exception:
            self.current_persona = {"system_prompt": "You are a helpful assistant."}
            return False

    def _load_memory(self):
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, 'r') as f:
                    self.memory = json.load(f)
            except:
                self.memory = {}
        else:
            self.memory = {}

    def _save_memory(self):
        with open(self.memory_file, 'w') as f:
            json.dump(self.memory, f)

    def generate_reply(self, model_id, tweet):
        if not model_id:
            return "Error: No text model selected."

        system_prompt = self.current_persona.get("system_prompt", "You are a helpful assistant.")

        # Add a note if we've interacted with this user before
        user = tweet.get("author", "")
        memory_context = ""
        if user in self.memory:
            times = self.memory[user]
            memory_context = f"\nNote: You have replied to @{user} {times} times before. They might be a regular."

        prompt = f"Write a short, engaging reply to the following tweet by @{user}:\n\n\"{tweet.get('text')}\"{memory_context}"

        reply = llm_client.generate_text(model_id, prompt, system_prompt)

        # Update memory
        self.memory[user] = self.memory.get(user, 0) + 1
        self._save_memory()

        return reply

text_agent = TextAgent()
