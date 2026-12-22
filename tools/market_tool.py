import random
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import requests
from configs.config import settings

logger = logging.getLogger("AgriSahayak.MarketTool")

# Official data.gov.in Agmarknet daily mandi prices dataset resource ID
AGMARKNET_RESOURCE_URL = (
    "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
)

# Static baseline commodity rates (INR/Quintal) & volatility for fallback/trend estimation
MOCK_MARKET_DATABASE = {
    "rice": {
        "base": 2400,
        "volatility": 0.05,
        "demand": "High",
        "states": ["Punjab", "Haryana", "West Bengal", "Andhra Pradesh", "Assam"],
    },
    "wheat": {
        "base": 2275,
        "volatility": 0.04,
        "demand": "Medium-High",
        "states": ["Punjab", "Haryana", "Uttar Pradesh", "Madhya Pradesh", "Assam"],
    },
    "maize": {
        "base": 1950,
        "volatility": 0.08,
        "demand": "Medium-High",
        "states": ["Karnataka", "Madhya Pradesh", "Bihar", "Rajasthan"],
    },
    "tomato": {
        "base": 1500,
        "volatility": 0.35,
        "demand": "High",
        "states": ["Maharashtra", "Karnataka", "Andhra Pradesh", "Uttar Pradesh"],
    },
    "potato": {
        "base": 1200,
        "volatility": 0.15,
        "demand": "High",
        "states": ["Uttar Pradesh", "West Bengal", "Bihar", "Gujarat"],
    },
    "cotton": {
        "base": 6620,
        "volatility": 0.06,
        "demand": "High",
        "states": ["Gujarat", "Maharashtra", "Telangana", "Punjab"],
    },
    "sugarcane": {
        "base": 315,
        "volatility": 0.01,
        "demand": "High",
        "states": ["Uttar Pradesh", "Maharashtra", "Karnataka", "Tamil Nadu"],
    },
    "banana": {
        "base": 1800,
        "volatility": 0.12,
        "demand": "High",
        "states": ["Tamil Nadu", "Maharashtra", "Gujarat", "Andhra Pradesh"],
    },
    "mango": {
        "base": 4500,
        "volatility": 0.25,
        "demand": "Very High",
        "states": ["Uttar Pradesh", "Andhra Pradesh", "Karnataka", "Gujarat"],
    },
}

# Regional price multipliers reflecting transport & local supply differences
STATE_PRICE_FACTORS = {
    "punjab": 1.00,
    "haryana": 1.02,
    "uttar pradesh": 0.96,
    "madhya pradesh": 0.95,
    "maharashtra": 1.04,
    "gujarat": 1.03,
    "karnataka": 1.05,
    "andhra pradesh": 1.01,
    "west bengal": 0.98,
    "assam": 1.09,
    "bihar": 0.94,
    "tamil nadu": 1.06,
    "rajasthan": 0.99,
}


def _fetch_agmarknet_live(commodity: str, state: Optional[str]) -> Optional[List[Dict[str, Any]]]:
    """Fetch live daily mandi prices from data.gov.in Agmarknet if DATA_GOV_API_KEY is set."""
    api_key = settings.DATA_GOV_API_KEY
    if not api_key:
        return None

    params: Dict[str, Any] = {
        "api-key": api_key,
        "format": "json",
        "limit": 10,
        "filters[commodity]": commodity.title(),
    }
    if state:
        params["filters[state]"] = state.title()

    try:
        resp = requests.get(AGMARKNET_RESOURCE_URL, params=params, timeout=8)
        if resp.status_code != 200:
            logger.warning(f"Agmarknet API HTTP {resp.status_code}: {resp.text[:200]}")
            return None

        raw_records = resp.json().get("records") or []
        if not raw_records:
            return None

        parsed: List[Dict[str, Any]] = []
        for r in raw_records[:5]:
            modal_p = float(r.get("modal_price") or 0)
            min_p = float(r.get("min_price") or modal_p * 0.92)
            max_p = float(r.get("max_price") or modal_p * 1.08)
            if modal_p <= 0:
                continue
            parsed.append({
                "commodity": r.get("commodity", commodity.title()),
                "market_name": r.get("market", "Local Mandi"),
                "state": r.get("state", state or "India"),
                "min_price": round(min_p, 2),
                "max_price": round(max_p, 2),
                "modal_price": round(modal_p, 2),
                "predicted_next_month_price": round(modal_p * 1.03, 2),
                "price_unit": "INR/Quintal",
                "updated_date": r.get("arrival_date", datetime.now().isoformat()),
                "source": "agmarknet_live",
            })
        return parsed or None
    except Exception as exc:
        logger.warning(f"Failed fetching live Agmarknet data: {exc}")
        return None


def get_market_prices_data(commodity: str, state: Optional[str] = None) -> Dict[str, Any]:
    """
    Returns mandi prices, nearest markets, trends, demand levels, and price predictions
    for a given agricultural commodity (live Agmarknet when DATA_GOV_API_KEY is set,
    otherwise deterministic state-adjusted fallback data).
    """
    commodity_clean = commodity.strip().lower()

    matched_commodity = None
    for name in MOCK_MARKET_DATABASE.keys():
        if name in commodity_clean:
            matched_commodity = name
            break

    if not matched_commodity:
        matched_commodity = "rice"

    meta = MOCK_MARKET_DATABASE[matched_commodity]
    state_to_use = state.strip().title() if state and state.strip() else meta["states"][0]

    # Try live Agmarknet data first
    live_records = _fetch_agmarknet_live(matched_commodity, state_to_use)
    data_source = "agmarknet_live" if live_records else "mock_baseline"

    # Seed RNG by date + commodity + state so different states get distinct rates
    rng = random.Random(
        f"{datetime.now().strftime('%Y%m%d')}:{matched_commodity}:{state_to_use.lower()}"
    )

    base_price = meta["base"] * STATE_PRICE_FACTORS.get(state_to_use.lower(), 1.0)
    vol = meta["volatility"]

    if live_records:
        records = live_records
        base_price = records[0]["modal_price"]
    else:
        mandis = [
            f"{state_to_use} Mandi A",
            f"{state_to_use} Central Mandi",
            f"{state_to_use} Rural Market",
        ]
        records = []
        for mandi in mandis:
            modifier = rng.uniform(-vol, vol)
            modal_price = base_price * (1 + modifier)
            min_price = modal_price * 0.92
            max_price = modal_price * 1.08

            trend_dir = rng.choice([1, -1])
            trend_factor = rng.uniform(0.02, 0.12) * trend_dir
            predicted_next = modal_price * (1 + trend_factor)

            records.append({
                "commodity": matched_commodity.title(),
                "market_name": mandi,
                "state": state_to_use,
                "min_price": round(min_price, 2),
                "max_price": round(max_price, 2),
                "modal_price": round(modal_price, 2),
                "predicted_next_month_price": round(predicted_next, 2),
                "price_unit": (
                    "INR/Quintal"
                    if matched_commodity != "sugarcane"
                    else "INR/Quintal (FRP equivalent)"
                ),
                "updated_date": datetime.now().isoformat(),
                "source": "mock_baseline",
            })

    # Generate Price Trends over last 6 months for chart rendering
    trend_history = []
    current_date = datetime.now()
    historical_base = base_price * rng.uniform(0.94, 1.03)
    for i in range(6, 0, -1):
        month_date = current_date - timedelta(days=i * 30)
        historical_base = historical_base * (1 + rng.uniform(-0.025, 0.035))
        trend_history.append({
            "month": month_date.strftime("%B"),
            "price": round(historical_base, 2),
        })
    trend_history.append({
        "month": current_date.strftime("%B"),
        "price": round(records[0]["modal_price"], 2),
    })

    current_modal = records[0]["modal_price"]
    predicted_modal = records[0]["predicted_next_month_price"]
    price_diff = predicted_modal - current_modal

    if price_diff > (current_modal * 0.03):
        best_selling_time = "In 3-4 weeks (Prices are expected to rise)"
        advice = (
            "Demand is rising and supply is tightening. "
            "If storage is available, holding stock could increase profit."
        )
    elif price_diff < -(current_modal * 0.03):
        best_selling_time = "Immediately (Prices expected to decline)"
        advice = (
            "Harvest arrivals are peaking. Sell immediately to avoid post-harvest "
            "losses and declining prices."
        )
    else:
        best_selling_time = "Next 1-2 weeks (Stable market)"
        advice = (
            "Market rates are stable. Selling in batches is recommended to average out fluctuations."
        )

    return {
        "commodity": matched_commodity.title(),
        "state": state_to_use,
        "demand": meta["demand"],
        "data_source": data_source,
        "price_history_6m": trend_history,
        "best_selling_time": best_selling_time,
        "selling_advice": advice,
        "mandis": records,
    }
