"""
Translation utility for AgriSahayak.

Supports IndicTrans2 (self-hosted open-source translation microservice),
Google Gemini API fallback, and a local dictionary for common UI labels.
"""

import logging
from typing import Optional
import requests
from configs.config import settings

logger = logging.getLogger("AgriSahayak.TranslationTool")

# Local mapping of languages for dropdowns and API consumers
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
    "or": "Odia (ଓড়িয়া)",
    "ur": "Urdu (اردو)",
}

# Mapping from ISO 639-1 codes to IndicTrans2 / FLORES-200 script tags
FLORES_LANG_CODES = {
    "en": "eng_Latn",
    "hi": "hin_Deva",
    "as": "asm_Beng",
    "bn": "ben_Beng",
    "ta": "tam_Taml",
    "te": "tel_Telu",
    "kn": "kan_Knda",
    "ml": "mal_Mlym",
    "mr": "mar_Deva",
    "pa": "pan_Guru",
    "gu": "guj_Gujr",
    "or": "ory_Orya",
    "ur": "urd_Arab",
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
        "An Agentic AI Farmer Assistant for Smart Agriculture": "स्मार्ट कृषि के लिए एक एजेंटिक एआई किसान सहायक",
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
        "An Agentic AI Farmer Assistant for Smart Agriculture": "স্মার্ট কৃষির জন্য একটি এজেন্টিক এআই কৃষক সহকারী",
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
        "An Agentic AI Farmer Assistant for Smart Agriculture": "ஸ்மார்ட் விவசாயத்திற்கான ஏஜென்டிக் ஏஐ விவசாயி உதவியாளர்",
    },
}


def to_flores_code(lang: Optional[str], default: str) -> str:
    """Convert a short language code (e.g. 'as') or FLORES tag ('asm_Beng') to FLORES-200."""
    if not lang:
        return default
    cleaned = lang.strip()
    if "_" in cleaned:
        return cleaned
    return FLORES_LANG_CODES.get(cleaned.lower(), default)


def _translate_via_indictrans2(
    text: str, target_lang: str, source_lang: str
) -> Optional[str]:
    """Call a running IndicTrans2 HTTP translation service if configured and reachable."""
    api_url = settings.INDICTRANS2_API_URL
    if not api_url:
        return None

    src_flores = to_flores_code(source_lang, settings.TRANSLATION_DEFAULT_SOURCE)
    tgt_flores = to_flores_code(target_lang, settings.TRANSLATION_DEFAULT_TARGET)

    try:
        response = requests.post(
            api_url,
            json={
                "text": text,
                "source_lang": src_flores,
                "target_lang": tgt_flores,
                "model": settings.INDICTRANS2_MODEL,
                "device": settings.TRANSLATION_DEVICE,
            },
            timeout=5,
        )
        if response.status_code == 200:
            data = response.json()
            translated = (
                data.get("translated_text")
                or data.get("translation")
                or (data.get("translations")[0] if isinstance(data.get("translations"), list) and data.get("translations") else None)
            )
            if translated:
                return str(translated).strip()
        else:
            logger.warning(
                f"IndicTrans2 service returned HTTP {response.status_code}: {response.text}"
            )
    except requests.RequestException as e:
        logger.warning(f"IndicTrans2 service unreachable at {api_url}: {e}")
    return None


def translate_text(text: str, target_lang: str, source_lang: str = "en") -> str:
    """
    Translates a block of text into the target Indian language.
    Uses IndicTrans2 when `TRANSLATION_PROVIDER=indictrans2`, falls back to
    Gemini API when `GEMINI_API_KEY` is configured, and finally uses the
    local dictionary or a tagged placeholder.
    """
    if not text or not target_lang:
        return text

    target_norm = target_lang.strip()
    source_norm = (source_lang or "en").strip()

    if target_norm.lower() == source_norm.lower():
        return text
    if (
        to_flores_code(target_norm, target_norm)
        == to_flores_code(source_norm, source_norm)
    ):
        return text

    target_key = target_norm.lower()

    # 1. Try IndicTrans2 microservice when enabled
    if settings.TRANSLATION_PROVIDER.lower() == "indictrans2":
        indic_res = _translate_via_indictrans2(text, target_norm, source_norm)
        if indic_res:
            return indic_res

    # 2. Try local mock translations for short static phrases
    if target_key in MOCK_TRANSLATION_DICT:
        translated = MOCK_TRANSLATION_DICT[target_key].get(text)
        if translated:
            return translated

    # 3. Fallback to Gemini API for dynamic translation when configured
    gemini_key = settings.GEMINI_API_KEY
    if gemini_key:
        try:
            from google import genai

            client = genai.Client(api_key=gemini_key)
            prompt = (
                f"Translate the following text into "
                f"{SUPPORTED_LANGUAGES.get(target_key, target_norm)}. "
                "Respond ONLY with the direct translation and nothing else. "
                f"No explanation, no intro.\n\nText: {text}"
            )

            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
            )
            if response.text:
                return response.text.strip()
        except Exception as e:
            logger.error(f"Gemini translation failed: {e}. Falling back to default.")

    # 4. Final fallback: simple tag formatting
    return f"{text} [{target_norm.upper()}]"
