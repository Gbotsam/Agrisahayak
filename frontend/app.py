import sys
import os

# Go up one directory level to the root 'agrisahayak' folder
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Now your import will work perfectly!
from configs.config import settings
import streamlit as st
import random
import uuid
import logging
from PIL import Image
from configs.config import settings

# Frontend utilities
from frontend.utils import (
    inject_custom_css,
    get_weather,
    get_market_prices,
    get_schemes,
    calculate_crop_yield,
    get_fertilizer_rec,
    run_chat_advisory,
    predict_crop_disease,
    render_market_chart,
    render_yield_scenarios_chart,
    BACKEND_URL
)
from tools.translation_tool import SUPPORTED_LANGUAGES, translate_text

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AgriSahayak.Frontend")

# 1. Page Configuration
st.set_page_config(
    page_title="AgriSahayak - AI Farmer Assistant",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Session States
if "session_id" not in st.session_state:
    st.session_state.session_id = f"farm-{str(uuid.uuid4())[:8]}"
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Inject custom green styling
inject_custom_css()

# --- SIDEBAR CONFIGURATION ---
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/sprout.png", width=70)
    st.markdown("<h2 style='color:#1B5E20; margin-top:0;'>AgriSahayak</h2>", unsafe_allow_html=True)
    st.markdown("*Your Agentic AI Assistant for Smart Agriculture*")
    
    st.divider()
    
    # 1. Language Selector
    lang_code = st.selectbox(
        "🗣️ Choose Language / भाषा चुनें",
        options=list(SUPPORTED_LANGUAGES.keys()),
        format_func=lambda x: SUPPORTED_LANGUAGES[x]
    )
    
    # 2. Location Settings
    location = st.text_input("📍 Your Location / आपका स्थान", value="Ludhiana")
    
    # 3. Session Details
    st.text_input("🔑 Session ID (History Key)", value=st.session_state.session_id, disabled=True)
    
    st.divider()
    st.markdown(
        """
        <div style='background-color:#E8F5E9; padding: 12px; border-radius: 8px; border-left: 4px solid #2E7D32;'>
        <h5 style='margin:0; color:#1B5E20;'>💡 Quick Tip</h5>
        <p style='margin:5px 0 0 0; font-size:0.85em; color:#33691E;'>
        Upload a picture of crop leaf to inspect diseases instantly in the <b>Crop Doctor</b> tab!
        </p>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    st.divider()
    st.caption("© 2026 AgriSahayak AI System. Coordinated by Google ADK.")

# Dynamic titles translating helper
def local_t(text: str) -> str:
    """Translates strings based on sidebar language selection."""
    return translate_text(text, lang_code)

# --- MAIN PAGE HEADER ---
st.markdown(f"<h1 class='premium-header'>🌾 AgriSahayak (कृषि सहायक)</h1>", unsafe_allow_html=True)
st.markdown(f"<p style='color:#558B2F; font-size:1.15em; margin-top:-15px;'>{local_t('An Agentic AI Farmer Assistant for Smart Agriculture')}</p>", unsafe_allow_html=True)

# Fetch global weather for dashboard headers
weather_data = get_weather(location)

# --- TABS DEFINITION ---
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    f"🏡 {local_t('Home Dashboard')}", 
    f"🩺 {local_t('Crop Health Overview')}", 
    f"🧪 {local_t('Recommended Fertilizers')}", 
    f"📊 {local_t('Yield Estimation')}", 
    f"📈 {local_t('Market Price Graph')}",
    f"📄 {local_t('Government Benefits')}"
])

# ==========================================
# TAB 1: HOME DASHBOARD
# ==========================================
with tab1:
    st.subheader(local_t("Current Weather"))
    
    # 3 Columns for weather details
    col1, col2, col3, col4 = st.columns(4)
    
    if weather_data.get("success"):
        with col1:
            st.markdown(
                f"""
                <div class="metric-card">
                    <p style="color:#555; font-size:0.9em; margin:0;">🌦️ {local_t("Current Weather")}</p>
                    <h2 style="color:#2E7D32; margin:5px 0;">{weather_data['temperature']} °C</h2>
                    <p style="color:#33691E; font-size:0.85em; margin:0;">{weather_data['description']}</p>
                </div>
                """, 
                unsafe_allow_html=True
            )
        with col2:
            rain_color = "#C62828" if weather_data['rain_probability'] > 60 else "#2E7D32"
            st.markdown(
                f"""
                <div class="metric-card" style="border-left: 5px solid {rain_color}">
                    <p style="color:#555; font-size:0.9em; margin:0;">🌧️ {local_t("Today's Rainfall Probability")}</p>
                    <h2 style="color:{rain_color}; margin:5px 0;">{weather_data['rain_probability']}%</h2>
                    <p style="color:#33691E; font-size:0.85em; margin:0;">{'Leaching alert! Delay fertilizer' if weather_data['rain_probability'] > 60 else 'Good for fertilizer application'}</p>
                </div>
                """, 
                unsafe_allow_html=True
            )
        with col3:
            st.markdown(
                f"""
                <div class="metric-card">
                    <p style="color:#555; font-size:0.9em; margin:0;">💧 Humidity</p>
                    <h2 style="color:#2E7D32; margin:5px 0;">{weather_data['humidity']}%</h2>
                    <p style="color:#33691E; font-size:0.85em; margin:0;">Wind Speed: {weather_data['wind_speed']} m/s</p>
                </div>
                """, 
                unsafe_allow_html=True
            )
        with col4:
            st.markdown(
                f"""
                <div class="metric-card">
                    <p style="color:#555; font-size:0.9em; margin:0;">📍 Region</p>
                    <h3 style="color:#2E7D32; margin:5px 0; font-size:1.2em;">{weather_data.get('formatted_address', 'N/A')}</h3>
                    <p style="color:#33691E; font-size:0.85em; margin:0;">Coords: {round(weather_data['lat'],2)}, {round(weather_data['lon'],2)}</p>
                </div>
                """, 
                unsafe_allow_html=True
            )
    else:
        st.warning("Weather services offline. Showing simulated details.")

    # Mandi Rates Snapshot
    st.divider()
    st.subheader(f"📈 {local_t('Market Price Graph')} (Mandi Snapshot)")
    
    col_crop, col_state = st.columns(2)
    with col_crop:
        selected_crop = st.selectbox("Select Crop", ["Rice", "Wheat", "Maize", "Tomato", "Potato", "Cotton", "Sugarcane", "Banana", "Mango"])
    with col_state:
        selected_state = st.selectbox("Select State", ["Punjab", "Haryana", "Maharashtra", "Uttar Pradesh", "Karnataka", "Gujarat", "Andhra Pradesh"])
        
    prices = get_market_prices(selected_crop, selected_state)
    
    if prices.get("mandis"):
        c_col1, c_col2, c_col3 = st.columns(3)
        mandi_info = prices["mandis"][0]
        with c_col1:
            st.metric("Modal Price", f"₹ {mandi_info['modal_price']} / Qtl", delta=None)
        with c_col2:
            st.metric("Price Range", f"₹{mandi_info['min_price']} - ₹{mandi_info['max_price']}")
        with c_col3:
            st.metric("Demand Status", prices["demand"])
            
        fig = render_market_chart(prices["price_history_6m"], selected_crop)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No prices found for selected combination.")

# ==========================================
# TAB 2: CROP DOCTOR (DISEASE DETECTION)
# ==========================================
with tab2:
    st.subheader(local_t("Disease Detections"))
    st.markdown("Upload plant leaf pictures to run real-time AI computer vision disease diagnosis.")
    
    col_input, col_result = st.columns([1, 1.2])
    
    with col_input:
        doctor_crop = st.selectbox("Crop Type", ["Rice", "Wheat", "Maize", "Tomato", "Potato", "Cotton", "Sugarcane", "Banana", "Mango"], key="doctor_crop")
        
        # Camera input + file uploaders
        uploaded_file = st.file_uploader("Upload leaf photograph", type=["png", "jpg", "jpeg"])
        camera_file = st.camera_input("Or take a photo using your camera")
        
        target_file = uploaded_file or camera_file
        
    with col_result:
        if target_file is not None:
            st.image(target_file, caption="Uploaded Leaf Specimen", width=300)
            
            if st.button("🧬 Analyze Crop Health"):
                with st.spinner("Diagnosing crop disease pattern..."):
                    img_bytes = target_file.read()
                    diag = predict_crop_disease(doctor_crop, img_bytes, st.session_state.session_id)
                    
                    if diag.get("success"):
                        st.success(f"Diagnosis Completed: **{diag['disease_name']}**")
                        st.metric("Classifier Confidence", f"{round(diag['confidence'] * 100, 2)}%")
                        
                        st.markdown(
                            f"""
                            <div style="background-color:#FFFDE7; padding: 15px; border-radius: 8px; border-left: 4px solid #FBC02D; margin-top:10px;">
                                <h6>📖 Description</h6>
                                <p style="font-size:0.9em; margin:0;">{diag['description']}</p>
                            </div>
                            <div style="background-color:#E8F5E9; padding: 15px; border-radius: 8px; border-left: 4px solid #2E7D32; margin-top:10px;">
                                <h6>🩺 Causes & Prevention</h6>
                                <p style="font-size:0.9em; margin:0;"><b>Causes:</b> {diag['causes']}</p>
                                <p style="font-size:0.9em; margin:5px 0 0 0;"><b>Prevention:</b> {diag['prevention']}</p>
                            </div>
                            <div style="background-color:#FFEBEE; padding: 15px; border-radius: 8px; border-left: 4px solid #D32F2F; margin-top:10px;">
                                <h6>💊 Treatment & Pesticides</h6>
                                <p style="font-size:0.9em; margin:0;"><b>Treatment:</b> {diag['treatment']}</p>
                                <p style="font-size:0.9em; margin:5px 0 0 0; color:#B71C1C;"><b>Pesticide Recommendation:</b> {diag['pesticide_suggestion']}</p>
                            </div>
                            """, 
                            unsafe_allow_html=True
                        )
                    else:
                        st.error(diag.get("error", "Failed to compile image analysis."))
        else:
            st.info("Awaiting image upload to diagnose.")

# ==========================================
# TAB 3: RECOMMENDED FERTILIZERS
# ==========================================
with tab3:
    st.subheader(local_t("Recommended Fertilizers"))
    st.markdown("Enter crop details and soil tests to get exact fertilizer recommendations.")
    
    f_col1, f_col2 = st.columns([1, 1.2])
    
    with f_col1:
        f_crop = st.selectbox("Target Crop", ["Rice", "Wheat", "Maize", "Tomato", "Potato", "Cotton", "Sugarcane", "Banana", "Mango"], key="f_crop")
        f_soil = st.selectbox("Soil Type", ["Loamy", "Clayey", "Sandy", "Black Soil", "Red Soil"])
        
        st.markdown("##### 🔬 Soil Test NPK Readings (mg/kg)")
        n_val = st.slider("Nitrogen (N)", 0.0, 200.0, 45.0)
        p_val = st.slider("Phosphorus (P)", 0.0, 200.0, 30.0)
        k_val = st.slider("Potassium (K)", 0.0, 300.0, 25.0)
        
        moisture_val = st.slider("Soil Moisture (%)", 0.0, 100.0, 45.0)
        
        rain_prob = weather_data.get("rain_probability", 0) if weather_data.get("success") else 0
        
    with f_col2:
        fertilizer_res = get_fertilizer_rec(f_crop, f_soil, n_val, p_val, k_val, moisture_val, rain_prob)
        
        st.markdown("### 🧪 Fertilizer Recommendations")
        
        col_n, col_p, col_k = st.columns(3)
        col_n.metric("Nitrogen Deficit", f"{fertilizer_res['n_deficit']} mg/kg")
        col_p.metric("Phosphorus Deficit", f"{fertilizer_res['p_deficit']} mg/kg")
        col_k.metric("Potassium Deficit", f"{fertilizer_res['k_deficit']} mg/kg")
        
        st.markdown(f"**Standard Dosage Recommendation:** \n`{fertilizer_res['standard_dosage']}`")
        
        st.divider()
        st.markdown("##### 🧪 Chemical Fertilizer Products")
        for chem in fertilizer_res["recommended_fertilizers"]:
            st.markdown(f"- 🧪 {chem}")
            
        st.markdown("##### 🌿 Organic Alternatives")
        for org in fertilizer_res["organic_alternatives"]:
            st.markdown(f"- 🌿 {org}")
            
        st.divider()
        
        # Leaching safety alert box
        if fertilizer_res.get("rain_warning_active"):
            st.error(f"🌧️ **Rain Warning**: {fertilizer_res['application_timing']}")
        else:
            st.success(f"☀️ **Application Timing**: {fertilizer_res['application_timing']}")
            
        st.info(f"💧 **Moisture Check**: {fertilizer_res['moisture_status']}")

# ==========================================
# TAB 4: YIELD ESTIMATION
# ==========================================
with tab4:
    st.subheader(local_t("Yield Estimation"))
    st.markdown("Estimate crop production based on land sizes and climate parameters.")
    
    y_col1, y_col2 = st.columns([1, 1.2])
    
    with y_col1:
        y_crop = st.selectbox("Crop to Predict", ["Rice", "Wheat", "Maize", "Tomato", "Potato", "Cotton", "Sugarcane", "Banana", "Mango"], key="y_crop")
        y_area = st.number_input("Cultivation Area (Hectares)", min_value=0.1, max_value=100.0, value=2.5)
        
        # Feed default climate from weather API if available
        default_temp = weather_data.get("temperature", 25.0) if weather_data.get("success") else 25.0
        y_temp = st.slider("Average Seasonal Temperature (°C)", 10.0, 45.0, float(default_temp))
        y_rain = st.slider("Total Seasonal Rainfall (mm)", 100.0, 3000.0, 850.0)
        y_soil = st.selectbox("Soil Type", ["Loamy", "Clayey", "Sandy", "Black Soil"], key="y_soil")
        
    with y_col2:
        yield_pred = calculate_crop_yield(y_crop, y_area, y_rain, y_temp, y_soil)
        
        st.markdown("### 📊 Harvest Estimations")
        
        m_col1, m_col2 = st.columns(2)
        m_col1.metric("Predicted Total Output", f"{yield_pred['total_predicted_production']} MT", help="Metric Tons")
        m_col2.metric("Calculated Productivity", f"{yield_pred['yield_per_hectare']} MT/Ha")
        
        st.progress(float(yield_pred["confidence_score"]))
        st.caption(f"Estimation Confidence Model: **{int(yield_pred['confidence_score'] * 100)}%**")
        
        # Scenarios chart
        if yield_pred.get("scenarios"):
            fig_sc = render_yield_scenarios_chart(yield_pred["scenarios"])
            st.plotly_chart(fig_sc, use_container_width=True)

# ==========================================
# TAB 5: AI ADVISORY CHAT
# ==========================================
with tab5:
    st.subheader("💬 AgriSahayak Agentic Advisor Chat")
    st.markdown("Ask the multi-agent system questions naturally in your chosen language.")
    
    # Render chat messages
    for chat in st.session_state.chat_history:
        role_label = "Farmer" if chat["role"] == "user" else "AgriSahayak AI"
        avatar = "🧑‍🌾" if chat["role"] == "user" else "🤖"
        with st.chat_message(chat["role"], avatar=avatar):
            st.markdown(f"**{role_label}**:\n{chat['content']}")
            
    # Chat Input
    user_query = st.chat_input("Ask a question (e.g. Will it rain tomorrow and should I use fertilizer for rice?)")
    
    if user_query:
        # Add to state and display
        st.session_state.chat_history.append({"role": "user", "content": user_query})
        with st.chat_message("user", avatar="🧑‍🌾"):
            st.markdown(f"**Farmer**:\n{user_query}")
            
        with st.spinner("Consulting agricultural specialist agents..."):
            res = run_chat_advisory(user_query, st.session_state.session_id, lang_code)
            reply = res.get("response", "Error linking with advisor workflow.")
            
            # Show active agents in UI to emphasize agentic framework
            agents_run = res.get("agents_run", [])
            if agents_run:
                st.caption(f"Agents coordinated: {', '.join([a.title() for a in agents_run])}")
                
            st.session_state.chat_history.append({"role": "assistant", "content": reply})
            
            with st.chat_message("assistant", avatar="🤖"):
                st.markdown(f"**AgriSahayak AI**:\n{reply}")
                
        st.rerun()

# ==========================================
# TAB 6: GOVERNMENT BENEFITS & REPORTS
# ==========================================
with tab6:
    st.subheader(local_t("Government Benefits"))
    st.markdown("Search for agricultural loans, subsidies, and insurance programs.")
    
    search_q = st.text_input("🔍 Search schemes (e.g. loan, subsidy, KCC)", value="")
    schemes = get_schemes(search_q)
    
    for s in schemes:
        with st.expander(s["name"]):
            st.markdown(f"**🎁 Benefits:** {s['benefits']}")
            st.markdown(f"**👥 Eligibility:** {s['eligibility']}")
            st.markdown("**📂 Required Documents:**")
            for doc in s["documents"]:
                st.markdown(f"- {doc}")
            st.markdown(f"**📝 Application Process:** {s['application_process']}")

    st.divider()
    st.subheader("📄 Export Advisory Reports")
    st.markdown("Download your current advisory log and data parameters for offline reference.")
    
    rep_col1, rep_col2, rep_col3 = st.columns(3)
    
    with rep_col1:
        st.markdown("###### Download PDF Report")
        pdf_url = f"{BACKEND_URL}/report?session_id={st.session_state.session_id}&format=pdf"
        st.markdown(f"[📥 Generate PDF Document]({pdf_url})", unsafe_allow_html=True)
    with rep_col2:
        st.markdown("###### Download CSV Log")
        csv_url = f"{BACKEND_URL}/report?session_id={st.session_state.session_id}&format=csv"
        st.markdown(f"[📥 Export CSV Spreadsheet]({csv_url})", unsafe_allow_html=True)
    with rep_col3:
        st.markdown("###### Download JSON Payload")
        json_url = f"{BACKEND_URL}/report?session_id={st.session_state.session_id}&format=json"
        st.markdown(f"[📥 Save JSON File]({json_url})", unsafe_allow_html=True)
