import os
import json
import google.generativeai as genai
from PIL import Image
import io

class GeminiEngine:
    def __init__(self):
        api_key = os.environ.get("GEMINI_API_KEY")
        if api_key:
            genai.configure(api_key=api_key)
        self.text_model = genai.GenerativeModel('gemini-2.5-flash')

    def optimize_prompt(self, raw_prompt: str) -> dict:
        instruction = (
            "You are a principal prompt engineer. Optimize the provided raw phrase into a highly descriptive, "
            "vivid generative AI prompt detailing artistic style, camera composition, atmospheric lighting, "
            "and hyper-detailed textures. Respond strictly using a standard JSON object containing three keys: "
            "'optimizedPrompt', 'modificationsApplied', and 'structuralExplanation'. "
            "Do not output markdown code blocks or wrapping strings."
        )
        try:
            response = self.text_model.generate_content(f"{instruction}\n\nRaw prompt: {raw_prompt}")
            clean_text = response.text.strip().replace("```json", "").replace("```", "")
            return json.loads(clean_text)
        except Exception as e:
            return {
                "optimizedPrompt": raw_prompt,
                "modificationsApplied": "Fallback mode activated.",
                "structuralExplanation": f"Error running real-time generation optimization: {str(e)}"
            }

    def deconstruct_image(self, image_bytes: bytes, mime_type: str) -> dict:
        instruction = (
            "Deconstruct this target image input into comprehensive stable diffusion structural instructions. "
            "Output structural variables back wrapped strictly in raw JSON without formatting envelopes or markdown fences: "
            '{"extractedPrompt": "detailed prompt text", "suggestedNegativePrompt": "unwanted attributes", "tags": ["tag1", "tag2"]}'
        )
        try:
            img = Image.open(io.BytesIO(image_bytes))
            # Direct multimodal delivery structure via standard API specifications
            response = self.text_model.generate_content([instruction, img])
            clean_text = response.text.strip().replace("```json", "").replace("```", "")
            return json.loads(clean_text)
        except Exception as e:
            return {
                "extractedPrompt": "Vision parsing execution anomaly.",
                "suggestedNegativePrompt": "",
                "tags": ["error"]
            }