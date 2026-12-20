import os
from typing import Any, Text, Dict, List
import requests
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher

AGRISAHAYAK_API_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")


class ActionQueryAgriSahayak(Action):
    """Forwards user chat messages from Rasa channels to the AgriSahayak FastAPI backend."""

    def name(self) -> Text:
        return "action_query_agrisahayak"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        user_text = tracker.latest_message.get("text", "")
        session_id = tracker.sender_id or "rasa-default"
        language = tracker.get_slot("language") or "en"

        try:
            resp = requests.post(
                f"{AGRISAHAYAK_API_URL}/chat",
                json={
                    "query": user_text,
                    "session_id": session_id,
                    "language": language,
                },
                timeout=15,
            )
            if resp.status_code == 200:
                reply = resp.json().get("response", "Sorry, I could not generate a response.")
            else:
                reply = f"AgriSahayak API returned status {resp.status_code}."
        except requests.RequestException as exc:
            reply = f"Unable to reach AgriSahayak backend at {AGRISAHAYAK_API_URL}: {exc}"

        dispatcher.utter_message(text=reply)
        return []
