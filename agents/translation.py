import logging
from typing import Dict, Any
from agents.base import BaseAgent
from tools.translation_tool import translate_text

logger = logging.getLogger("AgriSahayak.TranslationAgent")

TRANSLATION_INSTRUCTION = """
You are the Multilingual Translation Agent.
Your sole job is to translate user inputs, advisor notes, or dashboard reports into one of the target Indian languages.
You must use the translate_text tool.
Respond only with the exact translation.
"""

class TranslationAgent(BaseAgent):
    """Translates instructions and advisories between English and regional languages."""
    
    def __init__(self, model: str = None):
        super().__init__(
            name="TranslationAgent",
            instruction=TRANSLATION_INSTRUCTION,
            tools=[translate_text],
            model=model
        )

    def translate(self, text: str, target_lang: str, source_lang: str = "en") -> str:
        """Translates text directly using the translation tool."""
        return translate_text(text, target_lang, source_lang)
