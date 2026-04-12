import os
import json
import logging
from typing import Optional
from config import Config
import google.generativeai as genai
from groq import Groq
from openai import OpenAI
from utils import retry

logger = logging.getLogger(__name__)

class LLMClient:
    def __init__(self, provider: str, model: str, api_key: Optional[str] = None):
        self.provider = provider.lower()
        self.model = model
        
        if self.provider == "gemini":
            genai.configure(api_key=api_key or Config.GEMINI_API_KEY)
            self.client = genai.GenerativeModel(model)
        elif self.provider == "groq":
            self.client = Groq(api_key=api_key or Config.GROQ_API_KEY)
        elif self.provider == "openai":
            self.client = OpenAI(api_key=api_key or Config.OPENAI_API_KEY)
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")

    @retry(max_attempts=3)
    def call(self, system_prompt: str, user_prompt: str, 
             max_tokens: int = 800, temperature: float = 0.7,
             response_format: dict = None) -> str:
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
                request_kwargs = {
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "model": self.model,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                }
                if response_format is not None:
                    request_kwargs["response_format"] = response_format

                chat_completion = self.client.chat.completions.create(**request_kwargs)
                return chat_completion.choices[0].message.content

            elif self.provider == "openai":
                request_kwargs = {
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                }
                if response_format is not None:
                    request_kwargs["response_format"] = response_format

                response = self.client.chat.completions.create(**request_kwargs)
                return response.choices[0].message.content

        except Exception as e:
            logger.error(f"LLM call failed ({self.provider}): {e}")
            return f"Error: {e}"

    @retry(max_attempts=3)
    def call_json(self, system_prompt: str, user_prompt: str, schema_hint: str = None,
                  max_tokens: int = 2000, temperature: float = 0.2) -> dict:
        """Call LLM and parse response as JSON"""
        hint = f"\n\nPlease respond ONLY with a valid JSON following this structure: {schema_hint}" if schema_hint else ""
        json_response_format = {"type": "json_object"} if self.provider in {"groq", "openai"} else None
        response_formats = [json_response_format, None] if json_response_format else [None]
        
        import re

        last_response = ""

        for response_format in response_formats:
            text_response = self.call(
                system_prompt,
                user_prompt + hint,
                max_tokens=max_tokens,
                temperature=temperature,
                response_format=response_format,
            )
            last_response = text_response

            try:
                cleaned = re.sub(r"```json|```", "", text_response, flags=re.DOTALL).strip()

                match = re.search(r"\{.*\}", cleaned, re.DOTALL)

                if not match:
                    if response_format is not None:
                        logger.warning("JSON mode response could not be parsed; retrying without response_format.")
                        continue

                    logger.error(f"Failed to extract JSON: {text_response}")
                    return {"error": "Invalid JSON response", "raw": text_response}

                cleaned = match.group(0)

                return json.loads(cleaned)

            except Exception as e:
                if response_format is not None:
                    logger.warning(f"JSON mode decode failed: {e}. Retrying without response_format.")
                    continue

                logger.error(f"JSON decode failed: {e}")
                return {"error": "Invalid JSON response", "raw": text_response}

        return {"error": "Invalid JSON response", "raw": last_response}


    @retry(max_attempts=3)
    def call_structured(self, system_prompt: str, user_prompt: str, 
                       expected_fields: list, temperature: float = 0.7, max_tokens: int = 800) -> dict:
        """
        Call LLM with structured output validation
        
        Args:
            system_prompt: System prompt for context
            user_prompt: User prompt with question
            expected_fields: List of field names that MUST be in the response
            temperature: Temperature parameter
            max_tokens: Maximum tokens
        
        Returns:
            Validated dictionary with expected fields
        """
        schema_hint = f"Must include fields: {', '.join(expected_fields)}"
        result = self.call_json(
            system_prompt,
            user_prompt,
            schema_hint,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        
        # Validate that all expected fields are present
        if "error" not in result:
            missing_fields = [field for field in expected_fields if field not in result]
            if missing_fields:
                logger.warning(f"Missing fields in response: {missing_fields}. Attempting to extract...")
                # Try to extract what we can
                for field in missing_fields:
                    result[field] = f"Not provided in response"
        
        return result
