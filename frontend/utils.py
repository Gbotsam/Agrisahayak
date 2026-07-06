import streamlit as st
import requests
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import logging
from typing import Dict, Any, List, Optional
from configs.config import settings

logger = logging.getLogger("AgriSahayak.FrontendUtils")

BACKEND_URL = settings.BACKEND_URL

def inject_custom_css():
    """Injects custom aesthetic styles for cards, colors, and layout elements."""
    st.markdown(
        """
        <style>
        /* Main page adjustments */
        .main {
            background-color: #F9FBE7; /* Soft yellow-green background */
            font-family: 'Outfit', 'Inter', sans-serif;
        }
        
        /* Custom card styling with subtle shadow and border */
        .metric-card {
            background: rgba(255, 255, 255, 0.9);
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 4px 15px rgba(46, 125, 50, 0.08);
            border-left: 5px solid #2E7D32; /* Forest Green Accent */
            margin-bottom: 15px;
            transition: transform 0.2s ease-in-out;
        }
        .metric-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(46, 125, 50, 0.15);
        }
        
        /* Header badge styling */
        .premium-header {
            color: #1B5E20;
            font-weight: 800;
            margin-bottom: 25px;
            text-shadow: 1px 1px 2px rgba(0,0,0,0.05);
        }
        
        /* Language and side details */
        .status-badge {
            background-color: #E8F5E9;
            color: #2E7D32;
            padding: 4px 12px;
            border-radius: 20px;
            font-weight: 600;
            font-size: 0.85em;
            display: inline-block;
        }
        
        /* Status badge for alerts */
        .alert-badge {
            background-color: #FFEBEE;
            color: #C62828;
            padding: 4px 12px;
            border-radius: 20px;
            font-weight: 600;
            font-size: 0.85em;
            display: inline-block;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

# --- Backend REST Client Helpers ---

def get_weather(location: str) -> Dict[str, Any]:
    try:
        res = requests.get(f"{BACKEND_URL}/weather", params={"location": location}, timeout=10)
        if res.status_code == 200:
            return res.json()
    except Exception as e:
        logger.error(f"Failed to fetch weather: {e}")
    return {"success": False, "error": "Weather service offline."}

def get_market_prices(commodity: str, state: Optional[str] = None) -> Dict[str, Any]:
    try:
        params = {"commodity": commodity}
        if state:
            params["state"] = state
        res = requests.get(f"{BACKEND_URL}/market", params=params, timeout=10)
        if res.status_code == 200:
            return res.json()
    except Exception as e:
        logger.error(f"Failed to fetch market rates: {e}")
    return {"mandis": []}

def get_schemes(query: str = "") -> List[Dict[str, Any]]:
    try:
        res = requests.get(f"{BACKEND_URL}/schemes", params={"query": query}, timeout=10)
        if res.status_code == 200:
            return res.json()
    except Exception as e:
        logger.error(f"Failed to fetch schemes: {e}")
    return []

def calculate_crop_yield(crop: str, area: float, rainfall: float, temp: float, soil: str) -> Dict[str, Any]:
    try:
        payload = {"crop": crop, "area": area, "rainfall": rainfall, "temperature": temp, "soil_type": soil}
        res = requests.post(f"{BACKEND_URL}/yield", json=payload, timeout=10)
        if res.status_code == 200:
            return res.json()
    except Exception as e:
        logger.error(f"Failed to predict yield: {e}")
    return {"total_predicted_production": 0.0, "confidence_score": 0.0, "scenarios": []}

def get_fertilizer_rec(crop: str, soil: str, n: float, p: float, k: float, moisture: float, rain_prob: int) -> Dict[str, Any]:
    try:
        payload = {"crop": crop, "soil_type": soil, "n": n, "p": p, "k": k, "moisture": moisture, "weather_rain_prob": rain_prob}
        res = requests.post(f"{BACKEND_URL}/fertilizer", json=payload, timeout=10)
        if res.status_code == 200:
            return res.json()
    except Exception as e:
        logger.error(f"Failed to load fertilizer guidelines: {e}")
    return {"n_deficit": 0.0, "p_deficit": 0.0, "k_deficit": 0.0, "recommended_fertilizers": [], "organic_alternatives": [], "standard_dosage": "N/A", "moisture_status": "", "application_timing": ""}

def run_chat_advisory(query: str, session_id: str, language: str) -> Dict[str, Any]:
    try:
        payload = {"query": query, "session_id": session_id, "language": language}
        res = requests.post(f"{BACKEND_URL}/chat", json=payload, timeout=15)
        if res.status_code == 200:
            return res.json()
    except Exception as e:
        logger.error(f"Failed chat advisor workflow: {e}")
    return {"response": "I apologize, my central advisor workflow is currently unreachable. Please verify backend configurations."}

def predict_crop_disease(crop: str, image_bytes: bytes, session_id: str) -> Dict[str, Any]:
    try:
        files = {"image": ("leaf_img.jpg", image_bytes, "image/jpeg")}
        data = {"crop": crop, "session_id": session_id}
        res = requests.post(f"{BACKEND_URL}/predict-disease", files=files, data=data, timeout=20)
        if res.status_code == 200:
            return res.json()
    except Exception as e:
        logger.error(f"Failed to post image diagnosis request: {e}")
    return {"success": False, "error": "Disease classifier service currently offline."}

# --- Chart Rendering Helpers ---

def render_market_chart(price_history: List[Dict[str, Any]], commodity: str):
    """Draws line charts displaying price trends over past months."""
    df = pd.DataFrame(price_history)
    fig = px.line(
        df, 
        x="month", 
        y="price", 
        markers=True,
        title=f"6-Month Price Trend: {commodity.title()} (₹/Quintal)",
        labels={"month": "Month", "price": "Rate (₹)"},
        color_discrete_sequence=["#2E7D32"] # Forest Green line
    )
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=40, b=20),
        xaxis=dict(showgrid=True, gridcolor="#E0E0E0"),
        yaxis=dict(showgrid=True, gridcolor="#E0E0E0")
    )
    return fig

def render_yield_scenarios_chart(scenarios: List[Dict[str, Any]]):
    """Draws bar charts comparing yield forecasts under different weather events."""
    df = pd.DataFrame(scenarios)
    fig = px.bar(
        df,
        x="name",
        y="production",
        text="production",
        title="Production Outlook Under Varying Weather Scenarios",
        labels={"name": "Scenario", "production": "Yield (Metric Tons)"},
        color="production",
        color_continuous_scale=px.colors.sequential.Greens
    )
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=40, b=20),
        showlegend=False
    )
    fig.update_traces(textposition='outside')
    return fig
