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
        model: Optional[str] = None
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
            logger.warning(f"Agent '{self.name}' initialized in MOCK mode due to missing GEMINI_API_KEY.")

    def execute(self, prompt: str, history: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """
        Executes the agent's logic on a prompt, considering conversation history.
        Runs tool-calling and response generation.
        """
        logger.info(f"Agent '{self.name}' executing query: '{prompt[:60]}...'")
        
        if not self.api_key or not self.client:
            return self._execute_mock(prompt, history)
            
        try:
            # Map tools to Gemini SDK structures if available
            gemini_tools = []
            for tool in self.tools:
                gemini_tools.append(tool)

            # Build system instruction config
            config = types.GenerateContentConfig(
                system_instruction=self.instruction,
                temperature=0.2,
            )
            if gemini_tools:
                config.tools = gemini_tools
                
            # Compile contents (incorporating history if relevant)
            contents = []
            if history:
                for h in history[-5:]: # Keep last 5 exchanges to save tokens
                    role_tag = "user" if h["role"] == "user" else "model"
                    contents.append(types.Content(
                        role=role_tag,
                        parts=[types.Part.from_text(text=h["content"])]
                    ))
            
            contents.append(prompt)
            
            # Request generation
            # If the model requests tool calls, we execute them and send back the results
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=config
            )
            
            # Check for function calls (tools)
            # The google-genai client handles tool calling by checking if function_calls are returned.
            function_calls = response.function_calls
            if function_calls:
                tool_results = []
                for call in function_calls:
                    tool_name = call.name
                    arguments = call.args
                    logger.info(f"Agent '{self.name}' calling tool '{tool_name}' with args {arguments}")
                    
                    # Execute tool locally
                    tool_func = self._find_tool_by_name(tool_name)
                    if tool_func:
                        try:
                            # Convert args mapping to kwargs
                            result = tool_func(**arguments)
                            tool_results.append({
                                "tool_name": tool_name,
                                "args": arguments,
                                "result": result
                            })
                        except Exception as tool_err:
                            logger.error(f"Error executing tool '{tool_name}': {tool_err}")
                            tool_results.append({
                                "tool_name": tool_name,
                                "args": arguments,
                                "error": str(tool_err)
                            })
                    else:
                        tool_results.append({
                            "tool_name": tool_name,
                            "args": arguments,
                            "error": "Tool not found."
                        })
                
                # Now synthesize final response with tool outputs
                # We can feed the tool results back into the conversation or return them directly.
                # For simplified structured multi-agent workflows, returning both text and tool logs is extremely clean.
                summary_prompt = (
                    f"Original User Request: {prompt}\n\n"
                    f"Tool execution results: {tool_results}\n\n"
                    f"Synthesize the final answer based on the tool execution results."
                )
                
                final_response = self.client.models.generate_content(
                    model=self.model,
                    contents=summary_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=self.instruction,
                        temperature=0.3
                    )
                )
                
                return {
                    "agent": self.name,
                    "response": final_response.text,
                    "tool_calls": tool_results,
                    "success": True
                }
                
            return {
                "agent": self.name,
                "response": response.text,
                "tool_calls": [],
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Exception during Gemini agent execution for '{self.name}': {e}")
            return {
                "agent": self.name,
                "response": f"I encountered an issue executing my AI routine: {str(e)}",
                "tool_calls": [],
                "success": False
            }

    def _find_tool_by_name(self, name: str) -> Optional[Callable]:
        """Finds bound tool function by its name."""
        for tool in self.tools:
            if getattr(tool, "__name__", "") == name:
                return tool
        return None

    def _execute_mock(self, prompt: str, history: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """
        Mock execution of the agent when API keys are not supplied.
        Uses heuristics to trigger bound tools and returns meaningful text responses.
        """
        prompt_lower = prompt.lower()
        tool_results = []
        
        # Trigger tools based on simple keyword routing
        for tool in self.tools:
            tool_name = getattr(tool, "__name__", "")
            
            if "weather" in tool_name and ("weather" in prompt_lower or "rain" in prompt_lower or "temp" in prompt_lower):
                # Extract coordinates if any or default to major agricultural location Ludhiana
                lat, lon = 30.9010, 75.8573
                res = tool(lat=lat, lon=lon)
                tool_results.append({"tool_name": tool_name, "args": {"lat": lat, "lon": lon}, "result": res})
                
            elif "market" in tool_name and ("price" in prompt_lower or "market" in prompt_lower or "mandi" in prompt_lower or "cost" in prompt_lower):
                # Identify commodity
                commodity = "rice"
                for crop in ["wheat", "maize", "tomato", "potato", "cotton", "sugarcane", "banana", "mango"]:
                    if crop in prompt_lower:
                        commodity = crop
                        break
                res = tool(commodity=commodity)
                tool_results.append({"tool_name": tool_name, "args": {"commodity": commodity}, "result": res})
                
            elif "yield" in tool_name and ("yield" in prompt_lower or "predict" in prompt_lower or "production" in prompt_lower or "hectare" in prompt_lower):
                crop = "rice"
                for c in ["wheat", "maize", "tomato", "potato", "cotton", "sugarcane", "banana", "mango"]:
                    if c in prompt_lower:
                        crop = c
                        break
                res = tool(crop=crop, area=2.5, rainfall=800.0, temp=27.0)
                tool_results.append({"tool_name": tool_name, "args": {"crop": crop, "area": 2.5, "rainfall": 800.0, "temp": 27.0}, "result": res})
                
            elif "fertilizer" in tool_name and ("fertilizer" in prompt_lower or "urea" in prompt_lower or "npk" in prompt_lower or "potash" in prompt_lower):
                crop = "rice"
                for c in ["wheat", "maize", "tomato", "potato", "cotton", "sugarcane", "banana", "mango"]:
                    if c in prompt_lower:
                        crop = c
                        break
                res = tool(crop=crop, soil_type="Loamy", n=45.0, p=30.0, k=25.0, moisture=45.0)
                tool_results.append({"tool_name": tool_name, "args": {"crop": crop, "soil_type": "Loamy", "n": 45.0, "p": 30.0, "k": 25.0, "moisture": 45.0}, "result": res})
                
            elif "scheme" in tool_name and ("scheme" in prompt_lower or "pm-kisan" in prompt_lower or "insurance" in prompt_lower or "subsidy" in prompt_lower or "benefit" in prompt_lower or "kcc" in prompt_lower):
                res = tool(query=prompt)
                tool_results.append({"tool_name": tool_name, "args": {"query": prompt}, "result": res})

        # Synthesize reply based on tools run
        response_text = f"I am the **{self.name}** operating in demo mode (no Gemini API key detected). "
        if tool_results:
            response_text += "I ran my agricultural tools to analyze your query. Here is what I found:\n\n"
            for tr in tool_results:
                tool_name = tr["tool_name"]
                res = tr["result"]
                
                if "weather" in tool_name:
                    response_text += f"- **Weather Forecast**: The temperature is {res['temperature']}°C with {res['description']}. The probability of rain today is {res['rain_probability']}%.\n"
                elif "market" in tool_name:
                    response_text += f"- **Market Rates**: Mandi prices for {res['commodity']} in {res['state']} average around ₹{res['mandis'][0]['modal_price']}/Quintal. Best time to sell: {res['best_selling_time']}.\n"
                elif "yield" in tool_name:
                    response_text += f"- **Yield Estimate**: Estimated production for {res['crop']} on {res['area']} hectares is {res['total_predicted_production']} Metric Tons.\n"
                elif "fertilizer" in tool_name:
                    response_text += f"- **Fertilizer Advisory**: Standard recommended dosage is {res['standard_dosage']}. {res['application_timing']}\n"
                elif "scheme" in tool_name:
                    response_text += f"- **Government Schemes**: I found information on schemes matching your query. Eligible benefits include support under {res[0]['name'] if res else 'PM-KISAN'}.\n"
        else:
            response_text += (
                f"\n\nI understand your query: '{prompt}'. To unlock real AI responses and specific agricultural recommendations, "
                "please configure the `GEMINI_API_KEY` in the environment `.env` file."
            )
            
        return {
            "agent": self.name,
            "response": response_text,
            "tool_calls": tool_results,
            "success": True
        }
