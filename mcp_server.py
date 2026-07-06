import sys
import json
import logging
from typing import Dict, Any, List

# Import tools directly
from tools.weather_tool import get_weather_forecast
from tools.maps_tool import geocode_location
from tools.market_tool import get_market_prices_data
from tools.translation_tool import translate_text
from tools.yield_tool import calculate_yield
from tools.fertilizer_tool import recommend_fertilizer
from tools.scheme_tool import search_schemes

# Configure logging to stderr so it doesn't pollute stdout (which is used for JSON-RPC)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr
)
logger = logging.getLogger("AgriSahayak.MCPServer")

# List of exposed MCP tools
TOOLS_LIST = [
    {
        "name": "geocode_location",
        "description": "Resolves location names to latitude and longitude coordinates in India.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "location_name": {"type": "string", "description": "Name of the city, town or district."}
            },
            "required": ["location_name"]
        }
    },
    {
        "name": "get_weather_forecast",
        "description": "Retrieves weather forecast and rain probability for coordinates.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "lat": {"type": "number", "description": "Latitude coordinate."},
                "lon": {"type": "number", "description": "Longitude coordinate."}
            },
            "required": ["lat", "lon"]
        }
    },
    {
        "name": "get_market_prices_data",
        "description": "Retrieves mandi prices, demand levels, and price forecast for commodities.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "commodity": {"type": "string", "description": "Agricultural crop (e.g. rice, wheat, tomato)."},
                "state": {"type": "string", "description": "Optional Indian state name filter."}
            },
            "required": ["commodity"]
        }
    },
    {
        "name": "recommend_fertilizer",
        "description": "Calculates soil NPK nutrient deficits and recommends chemical/organic fertilizers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "crop": {"type": "string", "description": "Target crop type."},
                "soil_type": {"type": "string", "description": "Soil configuration type (e.g. Loamy, Sandy)."},
                "n": {"type": "number", "description": "Measured soil Nitrogen (mg/kg)."},
                "p": {"type": "number", "description": "Measured soil Phosphorus (mg/kg)."},
                "k": {"type": "number", "description": "Measured soil Potassium (mg/kg)."},
                "moisture": {"type": "number", "description": "Soil moisture percentage (0-100)."},
                "weather_rain_prob": {"type": "integer", "description": "Optional forecasted rain probability (%) to trigger wash-off warnings."}
            },
            "required": ["crop", "soil_type", "n", "p", "k", "moisture"]
        }
    },
    {
        "name": "calculate_yield",
        "description": "Calculates estimated crop production yield and confidence based on area and weather.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "crop": {"type": "string", "description": "Target crop type."},
                "area": {"type": "number", "description": "Cultivated land size in hectares."},
                "rainfall": {"type": "number", "description": "Seasonal rainfall forecast in mm."},
                "temp": {"type": "number", "description": "Average temperature forecast in Celsius."},
                "soil_type": {"type": "string", "description": "Optional soil type (e.g. Loamy)."}
            },
            "required": ["crop", "area", "rainfall", "temp"]
        }
    },
    {
        "name": "search_schemes",
        "description": "Searches and explains Indian government agricultural benefits, loans, and subsidies.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search phrase matching schemes (e.g. PM-KISAN, loan, subsidy)."}
            },
            "required": ["query"]
        }
    },
    {
        "name": "translate_text",
        "description": "Translates text strings between English and Indian regional languages.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Source text to translate."},
                "target_lang": {"type": "string", "description": "Two-letter language code (e.g. hi, ta, te, bn, mr)."},
                "source_lang": {"type": "string", "description": "Optional source language code (defaults to en)."}
            },
            "required": ["text", "target_lang"]
        }
    }
]

def handle_request(request: Dict[str, Any]) -> Dict[str, Any]:
    """Routes JSON-RPC request to appropriate MCP tool handlers."""
    method = request.get("method")
    params = request.get("params", {})
    req_id = request.get("id")

    logger.info(f"Received request: method='{method}' id={req_id}")

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "serverInfo": {
                    "name": "AgriSahayak-MCP-Server",
                    "version": "1.0.0"
                }
            }
        }

    elif method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": TOOLS_LIST
            }
        }

    elif method == "tools/call":
        tool_name = params.get("name")
        args = params.get("arguments", {})
        
        logger.info(f"Executing tool call: name='{tool_name}' args={args}")
        
        try:
            if tool_name == "geocode_location":
                res = geocode_location(location_name=args["location_name"])
            elif tool_name == "get_weather_forecast":
                res = get_weather_forecast(lat=float(args["lat"]), lon=float(args["lon"]))
            elif tool_name == "get_market_prices_data":
                res = get_market_prices_data(commodity=args["commodity"], state=args.get("state"))
            elif tool_name == "recommend_fertilizer":
                res = recommend_fertilizer(
                    crop=args["crop"],
                    soil_type=args["soil_type"],
                    n=float(args["n"]),
                    p=float(args["p"]),
                    k=float(args["k"]),
                    moisture=float(args["moisture"]),
                    weather_rain_prob=int(args.get("weather_rain_prob", 0))
                )
            elif tool_name == "calculate_yield":
                res = calculate_yield(
                    crop=args["crop"],
                    area=float(args["area"]),
                    rainfall=float(args["rainfall"]),
                    temp=float(args["temp"]),
                    soil_type=args.get("soil_type", "Loamy")
                )
            elif tool_name == "search_schemes":
                res = search_schemes(query=args["query"])
            elif tool_name == "translate_text":
                res = {"translated_text": translate_text(text=args["text"], target_lang=args["target_lang"], source_lang=args.get("source_lang", "en"))}
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Tool '{tool_name}' not found."}
                }

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(res, indent=2)
                        }
                    ]
                }
            }
        except Exception as e:
            logger.error(f"Error executing tool '{tool_name}': {e}")
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32000, "message": str(e)}
            }
            
    # Default JSON-RPC Error
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": "Method not found."}
    }

def main():
    """Main input loop parsing JSON-RPC messages from stdin."""
    logger.info("AgriSahayak MCP Server starting...")
    try:
        for line in sys.stdin:
            if not line.strip():
                continue
            try:
                request = json.loads(line)
                response = handle_request(request)
                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()
            except json.JSONDecodeError:
                logger.error("Failed to parse incoming JSON-RPC line.")
                sys.stdout.write(json.dumps({
                    "jsonrpc": "2.0",
                    "error": {"code": -32700, "message": "Parse error"}
                }) + "\n")
                sys.stdout.flush()
    except KeyboardInterrupt:
        logger.info("AgriSahayak MCP Server shutting down.")

if __name__ == "__main__":
    main()
