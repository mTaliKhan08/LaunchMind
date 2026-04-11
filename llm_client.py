import os
import json
import logging
from config import Config
import google.generativeai as genai
from groq import Groq
from openai import OpenAI
from utils import retry

logger = logging.getLogger(__name__)

class LLMClient:
    def __init__(self, provider: str, model: str):
        self.provider = provider.lower()
        self.model = model
        
        if self.provider == "gemini":
            genai.configure(api_key=Config.GEMINI_API_KEY)
            self.client = genai.GenerativeModel(model)
        elif self.provider == "groq":
            self.client = Groq(api_key=Config.GROQ_API_KEY)
        elif self.provider == "openai":
            self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")

    @retry(max_attempts=3)
    def call(self, system_prompt: str, user_prompt: str, 
             max_tokens: int = 2000, temperature: float = 0.7) -> str:
        """General text generation call"""
        try:
            if self.provider == "gemini":
                # Gemini handles system prompt as instruction
                full_prompt = f"System: {system_prompt}\nUser: {user_prompt}"
                response = self.client.generate_content(
                    full_prompt,
                    generation_config=genai.types.GenerationConfig(
                        max_output_tokens=max_tokens,
                        temperature=temperature
                    )
                )
                return response.text
            
            elif self.provider == "groq":
                chat_completion = self.client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    model=self.model,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                return chat_completion.choices[0].message.content

            elif self.provider == "openai":
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                return response.choices[0].message.content

        except Exception as e:
            logger.error(f"LLM call failed ({self.provider}): {e}")
            return f"Error: {e}"

    @retry(max_attempts=3)
    def call_json(self, system_prompt: str, user_prompt: str, schema_hint: str = None) -> dict:
        """Call LLM and parse response as JSON"""
        hint = f"\n\nPlease respond ONLY with a valid JSON following this structure: {schema_hint}" if schema_hint else ""
        text_response = self.call(system_prompt, user_prompt + hint)
        
        try:
            # Clean possible markdown formatting
            cleaned = text_response.strip().replace("```json", "").replace("```", "").strip()
            return json.loads(cleaned)
        except json.JSONDecodeError:
            logger.error(f"Failed to parse JSON from LLM: {text_response}")
            # Fallback/retry logic could go here
            return {"error": "Invalid JSON response", "raw": text_response}
