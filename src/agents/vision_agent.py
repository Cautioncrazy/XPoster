import base64
import os
import json
from src.utils.llm_client import llm_client

class VisionAgent:
    def __init__(self):
        self.personas_dir = "config/"
        self.current_persona = {}

    def load_persona(self, persona_name):
        filepath = os.path.join(self.personas_dir, f"{persona_name}.json")
        try:
            with open(filepath, 'r') as f:
                self.current_persona = json.load(f)
        except Exception:
            self.current_persona = {"vision_prompt": "Describe this image in a short, engaging tweet."}

    def generate_caption(self, model_id, image_path):
        if not model_id:
            return "Error: No vision model selected."

        try:
            with open(image_path, "rb") as image_file:
                base64_image = base64.b64encode(image_file.read()).decode('utf-8')
        except Exception as e:
            return f"Error reading image: {str(e)}"

        prompt = self.current_persona.get("vision_prompt", "Describe this image in a short, engaging tweet.")

        caption = llm_client.generate_vision(model_id, base64_image, prompt)
        return caption

vision_agent = VisionAgent()
