import logging
from typing import List, Callable, Dict, Any, Optional
from google import genai
from google.genai import types
from configs.config import settings

logger = logging.getLogger("AgriSahayak.BaseAgent")


class BaseAgent:
    """
    Standard base class representing an AI agent.
    Wrapper around Google GenAI Gemini APIs with support for instruction context and tools.
    """

    def __init__(
        self,
        name: str,
        instruction: str,
        tools: Optional[List[Callable]] = None,
        model: Optional[str] = None,
    ):
        self.name = name
        self.instruction = instruction
        self.tools = tools or []
        self.model = model or settings.GEMINI_MODEL
        self.api_key = settings.GEMINI_API_KEY

        # Initialize client if API key is present
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        else:
            self.client = None
            logger.warning(
                f"Agent '{self.name}' initialized in MOCK mode due to missing GEMINI_API_KEY."
            )

    def execute(
        self,
        prompt: str,
        history: Optional[List[Dict[str, Any]]] = None,
        max_tool_turns: int = 5,
    ) -> Dict[str, Any]:
        """
        Executes the agent's logic on a prompt, considering conversation history.
        Runs a multi-turn tool-calling loop and returns the final response.
        """
        logger.info(f"Agent '{self.name}' executing query: '{prompt[:60]}...'")

        if not self.api_key or not self.client:
            return self._execute_mock(prompt, history)

        try:
            # Build system instruction config
            config = types.GenerateContentConfig(
                system_instruction=self.instruction,
                temperature=0.2,
            )
            if self.tools:
                config.tools = list(self.tools)

            # Compile contents (incorporating history if relevant)
            contents: List[types.Content] = []
            if history:
                for h in history[-5:]:  # Keep last 5 exchanges to save tokens
                    role_tag = "user" if h.get("role") == "user" else "model"
                    text = str(h.get("content", ""))
                    if text:
                        contents.append(
                            types.Content(
                                role=role_tag,
                                parts=[types.Part.from_text(text=text)],
                            )
                        )

            # Wrap prompt in types.Content instead of appending a raw str
            contents.append(
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=prompt)],
                )
            )

            tool_results: List[Dict[str, Any]] = []
            response = None

            for _ in range(max_tool_turns):
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=config,
                )

                function_calls = response.function_calls
                if not function_calls:
                    return {
                        "agent": self.name,
                        "response": response.text or "",
                        "tool_calls": tool_results,
                        "success": True,
                    }

                # Preserve the model's function-call turn in history
                if response.candidates and response.candidates[0].content:
                    contents.append(response.candidates[0].content)

                function_response_parts: List[types.Part] = []

                for call in function_calls:
                    tool_name = call.name
                    arguments = dict(call.args) if call.args else {}
                    logger.info(
                        f"Agent '{self.name}' calling tool '{tool_name}' with args {arguments}"
                    )

                    tool_func = self._find_tool_by_name(tool_name)
                    if tool_func:
                        try:
                            result = tool_func(**arguments)
                            tool_results.append({
                                "tool_name": tool_name,
                                "args": arguments,
                                "result": result,
                            })
                            fn_payload: Dict[str, Any] = {"result": result}
                        except Exception as tool_err:
                            logger.error(
                                f"Error executing tool '{tool_name}': {tool_err}"
                            )
                            tool_results.append({
                                "tool_name": tool_name,
                                "args": arguments,
                                "error": str(tool_err),
                            })
                            fn_payload = {"error": str(tool_err)}
                    else:
                        tool_results.append({
                            "tool_name": tool_name,
                            "args": arguments,
                            "error": "Tool not found.",
                        })
                        fn_payload = {"error": "Tool not found."}

                    function_response_parts.append(
                        types.Part.from_function_response(
                            name=tool_name,
                            response=fn_payload,
                        )
                    )

                # Feed structured function responses back into the same conversation
                contents.append(
                    types.Content(
                        role="user",
                        parts=function_response_parts,
                    )
                )

            # Fallback if max_tool_turns was reached while model still requested tools
            final_text = response.text if response and response.text else (
                "I gathered the requested tool data but reached the maximum number of tool calls."
            )
            return {
                "agent": self.name,
                "response": final_text,
                "tool_calls": tool_results,
                "success": True,
            }

        except Exception as e:
            logger.error(f"Exception during Gemini agent execution for '{self.name}': {e}")
            return {
                "agent": self.name,
                "response": f"I encountered an issue executing my AI routine: {str(e)}",
                "tool_calls": [],
                "success": False,
            }

    def _find_tool_by_name(self, name: str) -> Optional[Callable]:
        """Finds bound tool function by its name."""
        for tool in self.tools:
            if getattr(tool, "__name__", "") == name:
                return tool
        return None

    def _execute_mock(
        self, prompt: str, history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Mock execution of the agent when API keys are not supplied.
        Uses heuristics to trigger bound tools and returns meaningful text responses.
        """
        prompt_lower = prompt.lower()
        tool_results = []

        # Trigger tools based on simple keyword routing
        for tool in self.tools:
            tool_name = getattr(tool, "__name__", "")

            if "weather" in tool_name and (
                "weather" in prompt_lower or "rain" in prompt_lower or "temp" in prompt_lower
            ):
                # Extract coordinates if any or default to major agricultural location Ludhiana
                lat, lon = 30.9010, 75.8573
                res = tool(lat=lat, lon=lon)
                tool_results.append({
                    "tool_name": tool_name,
                    "args": {"lat": lat, "lon": lon},
                    "result": res,
                })

            elif "market" in tool_name and (
                "price" in prompt_lower
                or "market" in prompt_lower
                or "mandi" in prompt_lower
                or "cost" in prompt_lower
            ):
                commodity = "rice"
                for crop in [
                    "wheat",
                    "maize",
                    "tomato",
                    "potato",
                    "cotton",
                    "sugarcane",
                    "banana",
                    "mango",
                ]:
                    if crop in prompt_lower:
                        commodity = crop
                        break
                res = tool(commodity=commodity)
                tool_results.append({
                    "tool_name": tool_name,
                    "args": {"commodity": commodity},
                    "result": res,
                })

            elif "yield" in tool_name and (
                "yield" in prompt_lower
                or "predict" in prompt_lower
                or "production" in prompt_lower
                or "hectare" in prompt_lower
            ):
                crop = "rice"
                for c in [
                    "wheat",
                    "maize",
                    "tomato",
                    "potato",
                    "cotton",
                    "sugarcane",
                    "banana",
                    "mango",
                ]:
                    if c in prompt_lower:
                        crop = c
                        break
                res = tool(crop=crop, area=2.5, rainfall=800.0, temp=27.0)
                tool_results.append({
                    "tool_name": tool_name,
                    "args": {"crop": crop, "area": 2.5, "rainfall": 800.0, "temp": 27.0},
                    "result": res,
                })

            elif "fertilizer" in tool_name and (
                "fertilizer" in prompt_lower
                or "urea" in prompt_lower
                or "npk" in prompt_lower
                or "potash" in prompt_lower
            ):
                crop = "rice"
                for c in [
                    "wheat",
                    "maize",
                    "tomato",
                    "potato",
                    "cotton",
                    "sugarcane",
                    "banana",
                    "mango",
                ]:
                    if c in prompt_lower:
                        crop = c
                        break
                res = tool(
                    crop=crop,
                    soil_type="Loamy",
                    n=45.0,
                    p=30.0,
                    k=25.0,
                    moisture=45.0,
                )
                tool_results.append({
                    "tool_name": tool_name,
                    "args": {
                        "crop": crop,
                        "soil_type": "Loamy",
                        "n": 45.0,
                        "p": 30.0,
                        "k": 25.0,
                        "moisture": 45.0,
                    },
                    "result": res,
                })

            elif "scheme" in tool_name and (
                "scheme" in prompt_lower
                or "pm-kisan" in prompt_lower
                or "insurance" in prompt_lower
                or "subsidy" in prompt_lower
                or "benefit" in prompt_lower
                or "kcc" in prompt_lower
            ):
                res = tool(query=prompt)
                tool_results.append({
                    "tool_name": tool_name,
                    "args": {"query": prompt},
                    "result": res,
                })

        # Synthesize reply based on tools run
        response_text = (
            f"I am the **{self.name}** operating in demo mode (no Gemini API key detected). "
        )
        if tool_results:
            response_text += (
                "I ran my agricultural tools to analyze your query. Here is what I found:\n\n"
            )
            for tr in tool_results:
                tool_name = tr["tool_name"]
                res = tr["result"]

                if "weather" in tool_name:
                    response_text += (
                        f"- **Weather Forecast**: The temperature is {res['temperature']}°C "
                        f"with {res['description']}. The probability of rain today is "
                        f"{res['rain_probability']}%.\n"
                    )
                elif "market" in tool_name:
                    mandis = res.get("mandis") or []
                    if mandis:
                        response_text += (
                            f"- **Market Rates**: Mandi prices for {res['commodity']} in "
                            f"{res['state']} average around ₹{mandis[0]['modal_price']}/Quintal. "
                            f"Best time to sell: {res['best_selling_time']}.\n"
                        )
                elif "yield" in tool_name:
                    response_text += (
                        f"- **Yield Estimate**: Estimated production for {res['crop']} on "
                        f"{res['area']} hectares is {res['total_predicted_production']} Metric Tons.\n"
                    )
                elif "fertilizer" in tool_name:
                    response_text += (
                        f"- **Fertilizer Advisory**: Standard recommended dosage is "
                        f"{res['standard_dosage']}. {res['application_timing']}\n"
                    )
                elif "scheme" in tool_name:
                    response_text += (
                        f"- **Government Schemes**: I found information on schemes matching your "
                        f"query. Eligible benefits include support under "
                        f"{res[0]['name'] if res else 'PM-KISAN'}.\n"
                    )
        else:
            response_text += (
                f"\n\nI understand your query: '{prompt}'. To unlock real AI responses and "
                "specific agricultural recommendations, please configure the `GEMINI_API_KEY` "
                "in the environment `.env` file."
            )

        return {
            "agent": self.name,
            "response": response_text,
            "tool_calls": tool_results,
            "success": True,
        }