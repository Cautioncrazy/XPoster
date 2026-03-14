import httpx
import json

class LLMClient:
    def __init__(self):
        self.ollama_url = "http://localhost:11434/api"
        self.lmstudio_url = "http://localhost:1234/v1"

    def get_available_models(self):
        models = []

        # Check Ollama
        try:
            with httpx.Client(timeout=2.0) as client:
                response = client.get(f"{self.ollama_url}/tags")
                if response.status_code == 200:
                    data = response.json()
                    for model in data.get("models", []):
                        models.append(f"ollama:{model['name']}")
        except Exception:
            pass # Ollama not running or reachable

        # Check LM Studio
        try:
            with httpx.Client(timeout=2.0) as client:
                response = client.get(f"{self.lmstudio_url}/models")
                if response.status_code == 200:
                    data = response.json()
                    for model in data.get("data", []):
                        models.append(f"lmstudio:{model['id']}")
        except Exception:
            pass # LM Studio not running or reachable

        return models

    def generate_text(self, model_id, prompt, system_prompt=""):
        if model_id.startswith("ollama:"):
            return self._generate_ollama(model_id.split(":", 1)[1], prompt, system_prompt)
        elif model_id.startswith("lmstudio:"):
            return self._generate_lmstudio(model_id.split(":", 1)[1], prompt, system_prompt)
        return "Error: Unknown model source."

    def _generate_ollama(self, model_name, prompt, system_prompt):
        try:
            payload = {
                "model": model_name,
                "prompt": prompt,
                "system": system_prompt,
                "stream": False
            }
            with httpx.Client(timeout=30.0) as client:
                response = client.post(f"{self.ollama_url}/generate", json=payload)
                if response.status_code == 200:
                    return response.json().get("response", "").strip()
                return f"Error: Ollama API returned status {response.status_code}"
        except Exception as e:
            return f"Error connecting to Ollama: {str(e)}"

    def _generate_lmstudio(self, model_name, prompt, system_prompt):
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            payload = {
                "model": model_name,
                "messages": messages,
                "temperature": 0.7
            }
            with httpx.Client(timeout=30.0) as client:
                response = client.post(f"{self.lmstudio_url}/chat/completions", json=payload)
                if response.status_code == 200:
                    return response.json()["choices"][0]["message"]["content"].strip()
                return f"Error: LM Studio API returned status {response.status_code}"
        except Exception as e:
            return f"Error connecting to LM Studio: {str(e)}"

    def generate_vision(self, model_id, base64_image, prompt):
        if model_id.startswith("ollama:"):
            return self._generate_vision_ollama(model_id.split(":", 1)[1], base64_image, prompt)
        elif model_id.startswith("lmstudio:"):
            return self._generate_vision_lmstudio(model_id.split(":", 1)[1], base64_image, prompt)
        return "Error: Unknown model source."

    def _generate_vision_ollama(self, model_name, base64_image, prompt):
        try:
            payload = {
                "model": model_name,
                "prompt": prompt,
                "images": [base64_image],
                "stream": False
            }
            with httpx.Client(timeout=60.0) as client:
                response = client.post(f"{self.ollama_url}/generate", json=payload)
                if response.status_code == 200:
                    return response.json().get("response", "").strip()
                return f"Error: Ollama Vision API returned {response.status_code}"
        except Exception as e:
            return f"Error connecting to Ollama Vision: {str(e)}"

    def _generate_vision_lmstudio(self, model_name, base64_image, prompt):
        try:
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ]
            payload = {
                "model": model_name,
                "messages": messages,
                "temperature": 0.7
            }
            with httpx.Client(timeout=60.0) as client:
                response = client.post(f"{self.lmstudio_url}/chat/completions", json=payload)
                if response.status_code == 200:
                    return response.json()["choices"][0]["message"]["content"].strip()
                return f"Error: LM Studio Vision API returned {response.status_code}"
        except Exception as e:
            return f"Error connecting to LM Studio Vision: {str(e)}"

llm_client = LLMClient()
