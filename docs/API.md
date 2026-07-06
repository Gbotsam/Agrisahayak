# REST API Documentation

This document outlines the API endpoints exposed by the AgriSahayak FastAPI backend.

## Endpoint Index

### 1. Unified Advisory Chat
- **URL:** `/chat`
- **Method:** `POST`
- **Request Body:**
  ```json
  {
    "query": "Will it rain tomorrow in Ludhiana and what is the rice mandi price?",
    "session_id": "farm-session-123",
    "language": "en"
  }
  ```
- **Response:**
  ```json
  {
    "query": "Will it rain tomorrow in Ludhiana and what is the rice mandi price?",
    "session_id": "farm-session-123",
    "language": "en",
    "response": "### 🌤️ Weather Forecast...\n### 📈 Market Rates...",
    "agents_run": ["weather", "market"],
    "entities": {"crop": "rice", "location": "Ludhiana"}
  }
  ```

---

### 2. Crop Disease Classification (Crop Doctor)
- **URL:** `/predict-disease`
- **Method:** `POST`
- **Content-Type:** `multipart/form-data`
- **Request Parameters:**
  - `crop` (string, mandatory): e.g. "Rice", "Tomato"
  - `session_id` (string, optional)
  - `image` (file, mandatory): Image file of leaf
- **Response:**
  ```json
  {
    "success": true,
    "crop": "Rice",
    "disease_name": "Rice Blast (Pyricularia oryzae)",
    "confidence": 0.89,
    "description": "Spindle-shaped lesions with gray centers on leaves.",
    "causes": "High humidity, prolonged leaf wetness.",
    "prevention": "Proper plant spacing, avoid over-fertilization.",
    "treatment": "Apply protective fungicides containing Tricyclazole.",
    "pesticide_suggestion": "Tricyclazole 75% WP @ 120g/acre."
  }
  ```

---

### 3. Fertilizer Recommendation
- **URL:** `/fertilizer`
- **Method:** `POST`
- **Request Body:**
  ```json
  {
    "crop": "maize",
    "soil_type": "Clayey",
    "n": 45.0,
    "p": 30.0,
    "k": 25.0,
    "moisture": 50.0,
    "weather_rain_prob": 15
  }
  ```
- **Response:**
  ```json
  {
    "crop": "Maize",
    "soil_type": "Clayey",
    "n_deficit": 70.0,
    "p_deficit": 30.0,
    "k_deficit": 25.0,
    "recommended_fertilizers": [
      "Urea (46% N) to quickly restore nitrogen levels.",
      "Single Super Phosphate (SSP) or DAP."
    ],
    "organic_alternatives": [
      "Well-rotted farmyard manure (FYM) or Compost (10-15 tons/acre)."
    ],
    "standard_dosage": "120 kg/acre Urea, 75 kg/acre SSP, 40 kg/acre MOP",
    "moisture_status": "50.0% ( Soil moisture is optimal for nutrient uptake. )",
    "application_timing": "Apply fertilizer in the morning or late afternoon when temperatures are cooler.",
    "rain_warning_active": false
  }
  ```

---

### 4. Yield Prediction
- **URL:** `/yield`
- **Method:** `POST`
- **Request Body:**
  ```json
  {
    "crop": "wheat",
    "area": 2.5,
    "rainfall": 600.0,
    "temperature": 18.0,
    "soil_type": "Loamy"
  }
  ```
- **Response:**
  ```json
  {
    "crop": "Wheat",
    "area": 2.5,
    "rainfall": 600.0,
    "temperature": 18.0,
    "soil_type": "Loamy",
    "yield_per_hectare": 3.57,
    "total_predicted_production": 8.92,
    "confidence_score": 0.95,
    "scenarios": [
      {"name": "Drought Scenario (-30% Rain)", "production": 6.25},
      {"name": "Ideal Scenario (Optimum Weather)", "production": 8.92},
      {"name": "Predicted Production", "production": 8.92}
    ],
    "unit": "Metric Tons"
  }
  ```

---

### 5. Weather Lookup
- **URL:** `/weather`
- **Method:** `GET`
- **Query Parameters:**
  - `location` (string, optional)
  - `lat` (float, optional)
  - `lon` (float, optional)

---

### 6. Mandi Market Index
- **URL:** `/market`
- **Method:** `GET`
- **Query Parameters:**
  - `commodity` (string, default "rice")
  - `state` (string, optional)

---

### 7. Government Schemes Directory
- **URL:** `/schemes`
- **Method:** `GET`
- **Query Parameters:**
  - `query` (string, optional)

---

### 8. Direct Translation helper
- **URL:** `/translate`
- **Method:** `POST`
- **Request Body:**
  ```json
  {
    "text": "Hello Farmer",
    "target_lang": "hi",
    "source_lang": "en"
  }
  ```

---

### 9. PDF/CSV Advisory Reports
- **URL:** `/report`
- **Method:** `POST`
- **Request Body:**
  ```json
  {
    "session_id": "farm-session-123",
    "format": "pdf"
  }
  ```
- **Response:** File stream (PDF / CSV) or JSON response.
