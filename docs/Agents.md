# AgriSahayak Multi-Agent System

This document outlines the specialized agents in the AgriSahayak repository, detailing their prompt configurations, system instructions, and toolsets.

## Specialized Agent Index

All agents inherit from `BaseAgent` defined in `agents/base.py`.

---

### 1. Master Agent
- **Module:** `agents.master.MasterAgent`
- **Purpose:** Acts as the entrypoint parser, performing intent classification, routing queries, and extracting entity variables (crop, location, area, NPK, moisture).
- **Instruction Prompt:** Analyzes natural language inputs to determine which subset of specialized agents must be executed, planning concurrent or sequential task cycles.
- **Bound Tools:** None.

---

### 2. Crop Disease Agent
- **Module:** `agents.disease.CropDiseaseAgent`
- **Purpose:** Diagnoses crop illnesses, describes symptoms, highlights causes, and prescribes treatment.
- **Instruction Prompt:** Analyzes visual diagnostics and plant symptom descriptions, recommending chemical (pesticide/dosage) and organic controls.
- **Bound Tools:**
  - `diagnose_plant_disease`: pre-processes upload leaf frames and runs neural/heuristic vision analyses.

---

### 3. Weather Agent
- **Module:** `agents.weather.WeatherAgent`
- **Purpose:** Fetches meteorological conditions and calculates precipitation warnings.
- **Instruction Prompt:** Resolves query location names to coordinates, fetches forecasts, and interprets rain/temp parameters for farming risks.
- **Bound Tools:**
  - `geocode_location`: translates place names into GPS coordinates.
  - `get_weather_forecast`: calls open weather endpoints for forecasts.

---

### 4. Yield Prediction Agent
- **Module:** `agents.yield_pred.YieldPredictionAgent`
- **Purpose:** Runs empirical prediction calculations for crop output.
- **Instruction Prompt:** Estimates harvest tonnage and identifies yield-limiting environmental factors.
- **Bound Tools:**
  - `calculate_yield`: mathematical response curve calculator based on temperature, rainfall, and acreage.

---

### 5. Market Intelligence Agent
- **Module:** `agents.market.MarketIntelligenceAgent`
- **Purpose:** Retrieves commodity pricing indexes and provides selling advice.
- **Instruction Prompt:** Finds mandi price benchmarks (min, max, modal), projects next-month trends, and details selling schedules.
- **Bound Tools:**
  - `get_market_prices_data`: retrieves mandi databases and historical averages.

---

### 6. Fertilizer Recommendation Agent
- **Module:** `agents.fertilizer.FertilizerRecommendationAgent`
- **Purpose:** Prescribes chemical and organic soil treatments.
- **Instruction Prompt:** Computes nutrient deficits from soil measurements and alerts farmers to delay application if heavy rain is forecasted.
- **Bound Tools:**
  - `recommend_fertilizer`: calculates NPK deficits and recommends treatments.

---

### 7. Government Scheme Agent
- **Module:** `agents.scheme.GovernmentSchemeAgent`
- **Purpose:** Retrieves agricultural credits, subsidies, and insurance programs.
- **Instruction Prompt:** Indexes benefits and guides farmers through eligibility criteria, required documents, and application steps.
- **Bound Tools:**
  - `search_schemes`: filters national and regional scheme databases.

---

### 8. Translation Agent
- **Module:** `agents.translation.TranslationAgent`
- **Purpose:** Converts queries and advisories into regional Indian languages.
- **Bound Tools:**
  - `translate_text`: translates strings into 13 supported Indian languages.

---

### 9. Response Synthesizer
- **Module:** `agents.synthesizer.ResponseSynthesizer`
- **Purpose:** Merges individual sub-agent reports into a single, cohesive, respectful farmer advisory report.
- **Bound Tools:** None.
