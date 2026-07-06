import random
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

logger = logging.getLogger("AgriSahayak.MarketTool")

# Static dictionary of typical base commodity prices (per quintal in INR) and volatility
MOCK_MARKET_DATABASE = {
    "rice": {"base": 2400, "volatility": 0.05, "demand": "High", "states": ["Punjab", "Haryana", "West Bengal", "Andhra Pradesh"]},
    "wheat": {"base": 2200, "volatility": 0.04, "demand": "Medium", "states": ["Punjab", "Haryana", "Uttar Pradesh", "Madhya Pradesh"]},
    "maize": {"base": 1900, "volatility": 0.08, "demand": "Medium-High", "states": ["Karnataka", "Madhya Pradesh", "Bihar", "Rajasthan"]},
    "tomato": {"base": 1500, "volatility": 0.35, "demand": "High", "states": ["Maharashtra", "Karnataka", "Andhra Pradesh", "Uttar Pradesh"]},
    "potato": {"base": 1200, "volatility": 0.15, "demand": "High", "states": ["Uttar Pradesh", "West Bengal", "Bihar", "Gujarat"]},
    "cotton": {"base": 6500, "volatility": 0.06, "demand": "High", "states": ["Gujarat", "Maharashtra", "Telangana", "Punjab"]},
    "sugarcane": {"base": 315, "volatility": 0.01, "demand": "High", "states": ["Uttar Pradesh", "Maharashtra", "Karnataka", "Tamil Nadu"]}, # Per Tonne, but standardizing
    "banana": {"base": 1800, "volatility": 0.12, "demand": "High", "states": ["Tamil Nadu", "Maharashtra", "Gujarat", "Andhra Pradesh"]},
    "mango": {"base": 4500, "volatility": 0.25, "demand": "Very High", "states": ["Uttar Pradesh", "Andhra Pradesh", "Karnataka", "Gujarat"]}
}

def get_market_prices_data(commodity: str, state: Optional[str] = None) -> Dict[str, Any]:
    """
    Returns mandi prices, nearest markets, trends, demand levels, and price predictions
    for a given agricultural commodity.
    """
    commodity_clean = commodity.strip().lower()
    
    # Try finding the commodity match
    matched_commodity = None
    for name in MOCK_MARKET_DATABASE.keys():
        if name in commodity_clean:
            matched_commodity = name
            break
            
    if not matched_commodity:
        matched_commodity = "rice"  # Fallback default

    meta = MOCK_MARKET_DATABASE[matched_commodity]
    state_to_use = state if state else meta["states"][0]
    
    # Generate prices based on base and volatility
    base_price = meta["base"]
    vol = meta["volatility"]
    
    # Mandis names in that state
    mandis = [f"{state_to_use} Mandi A", f"{state_to_use} Central Mandi", f"{state_to_use} Rural Market"]
    
    records = []
    # Seed based on date and commodity to make prices look stable throughout the day
    random.seed(datetime.now().strftime("%Y%m%d") + matched_commodity)
    
    for mandi in mandis:
        modifier = random.uniform(-vol, vol)
        modal_price = base_price * (1 + modifier)
        min_price = modal_price * 0.92
        max_price = modal_price * 1.08
        
        # Predicted price next month (trend)
        trend_dir = random.choice([1, -1])
        trend_factor = random.uniform(0.02, 0.12) * trend_dir
        predicted_next = modal_price * (1 + trend_factor)
        
        records.append({
            "commodity": matched_commodity.title(),
            "market_name": mandi,
            "state": state_to_use,
            "min_price": round(min_price, 2),
            "max_price": round(max_price, 2),
            "modal_price": round(modal_price, 2),
            "predicted_next_month_price": round(predicted_next, 2),
            "price_unit": "INR/Quintal" if matched_commodity != "sugarcane" else "INR/Quintal (FRP equivalent)",
            "updated_date": datetime.now().isoformat()
        })
        
    # Generate Price Trends over last 6 months for chart rendering
    trend_history = []
    current_date = datetime.now()
    historical_base = base_price
    for i in range(6, -1, -1):
        month_date = current_date - timedelta(days=i*30)
        modifier = random.uniform(-vol * 0.8, vol * 0.8)
        # Add seasonality/trend line
        historical_base = historical_base * (1 + random.uniform(-0.02, 0.03))
        trend_history.append({
            "month": month_date.strftime("%B"),
            "price": round(historical_base, 2)
        })

    # Decide best selling time
    current_modal = records[0]["modal_price"]
    predicted_modal = records[0]["predicted_next_month_price"]
    price_diff = predicted_modal - current_modal
    
    if price_diff > (current_modal * 0.03):
        best_selling_time = "In 3-4 weeks (Prices are expected to rise)"
        advice = "Demand is rising and supply is tightening. If storage is available, holding stock could increase profit."
    elif price_diff < -(current_modal * 0.03):
        best_selling_time = "Immediately (Prices expected to decline)"
        advice = "Harvest arrivals are peaking. Sell immediately to avoid post-harvest losses and declining prices."
    else:
        best_selling_time = "Next 1-2 weeks (Stable market)"
        advice = "Market rates are stable. Selling in batches is recommended to average out fluctuations."

    return {
        "commodity": matched_commodity.title(),
        "state": state_to_use,
        "demand": meta["demand"],
        "price_history_6m": trend_history,
        "best_selling_time": best_selling_time,
        "selling_advice": advice,
        "mandis": records
    }
