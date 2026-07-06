import logging
from typing import Dict, Any, Optional
from configs.config import settings
# We'll import Gemini translation later dynamically when we set up the Gemini API client.

logger = logging.getLogger("AgriSahayak.TranslationTool")

# Local mapping of languages for dropdowns
SUPPORTED_LANGUAGES = {
    "en": "English",
    "hi": "Hindi (हिन्दी)",
    "as": "Assamese (অসমীয়া)",
    "bn": "Bengali (বাংলা)",
    "ta": "Tamil (தமிழ்)",
    "te": "Telugu (తెలుగు)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "ml": "Malayalam (മലയാളം)",
    "mr": "Marathi (मराठी)",
    "pa": "Punjabi (ਪੰਜਾਬੀ)",
    "gu": "Gujarati (ગુજરાતી)",
    "or": "Odia (ওড়িয়া)",
    "ur": "Urdu (اردو)"
}

# Offline translations dictionary for common dashboard labels
MOCK_TRANSLATION_DICT = {
    "hi": {
        "Current Weather": "वर्तमान मौसम",
        "Today's Rainfall Probability": "आज वर्षा की संभावना",
        "Crop Health Overview": "फसल स्वास्थ्य अवलोकन",
        "Disease Detections": "रोग का पता लगाना",
        "Farm Insights": "कृषि अंतर्दृष्टि",
        "Yield Estimation": "उपज अनुमान",
        "Market Price Graph": "बाजार मूल्य ग्राफ",
        "Recommended Fertilizers": "अनुशंसित उर्वरक",
        "Government Benefits": "सरकारी लाभ",
        "Recent Conversations": "हाल की बातचीत",
        "An Agentic AI Farmer Assistant for Smart Agriculture": "स्मार्ट कृषि के लिए एक एजेंटिक एआई किसान सहायक"
    },
    "bn": {
        "Current Weather": "বর্তমান আবহাওয়া",
        "Today's Rainfall Probability": "আজ বৃষ্টির সম্ভাবনা",
        "Crop Health Overview": "ফসল স্বাস্থ্য পর্যবেক্ষণ",
        "Disease Detections": "রোগ সনাক্তকরণ",
        "Farm Insights": "খামার অন্তর্দৃষ্টি",
        "Yield Estimation": "ফলন অনুমান",
        "Market Price Graph": "বাজার মূল্যের গ্রাফ",
        "Recommended Fertilizers": "প্রস্তাবিত সার",
        "Government Benefits": "সরকারী সুবিধা",
        "Recent Conversations": "সাম্প্রতিক কথোপকথন",
        "An Agentic AI Farmer Assistant for Smart Agriculture": "স্মার্ট কৃষির জন্য একটি এজেন্টিক এআই কৃষক সহকারী"
    },
    "ta": {
        "Current Weather": "தற்போதைய வானிலை",
        "Today's Rainfall Probability": "இன்றைய மழைக்கான வாய்ப்பு",
        "Crop Health Overview": "பயிர் ஆரோக்கிய கண்ணோட்டம்",
        "Disease Detections": "நோய் கண்டறிதல்",
        "Farm Insights": "பண்ணை நுண்ணறிவு",
        "Yield Estimation": "மகசூல் மதிப்பீடு",
        "Market Price Graph": "சந்தை விலை வரைபடம்",
        "Recommended Fertilizers": "பரிந்துரைக்கப்பட்ட உரங்கள்",
        "Government Benefits": "அரசு நன்மைகள்",
        "Recent Conversations": "சமீபத்திய உரையாடல்கள்",
        "An Agentic AI Farmer Assistant for Smart Agriculture": "ஸ்மார்ட் விவசாயத்திற்கான ஏஜென்டிக் ஏஐ விவசாயி உதவியாளர்"
    }
}

def translate_text(text: str, target_lang: str, source_lang: str = "en") -> str:
    """
    Translates a block of text into the target Indian language.
    Utilizes the Gemini API for robust translation if available, else falls back to local map.
    """
    if not text or target_lang == source_lang:
        return text

    target_lang = target_lang.lower()
    
    # Try local mock translations for short static phrases
    if target_lang in MOCK_TRANSLATION_DICT:
        translated = MOCK_TRANSLATION_DICT[target_lang].get(text)
        if translated:
            return translated

    # If Gemini is configured, use it as a highly competent translator
    gemini_key = settings.GEMINI_API_KEY
    if gemini_key:
        try:
            # We will use the Google GenAI SDK (google-genai) to do translation
            from google import genai
            client = genai.Client(api_key=gemini_key)
            prompt = f"Translate the following text into {SUPPORTED_LANGUAGES.get(target_lang, target_lang)}. Respond ONLY with the direct translation and nothing else. No explanation, no intro.\n\nText: {text}"
            
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt
            )
            if response.text:
                return response.text.strip()
        except Exception as e:
            logger.error(f"Gemini translation failed: {e}. Falling back to default.")
            
    # Fallback: simple tag formatting
    return f"{text} [{target_lang.upper()}]"
