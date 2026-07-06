import logging
import io
import csv
from typing import Optional, List
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Query
from fastapi.responses import StreamingResponse, JSONResponse
from sqlalchemy.orm import Session

from database.db import get_db, init_db
from database.repository import SqliteRepository
from workflows.orchestrator import WorkflowOrchestrator
from tools.disease_tool import diagnose_plant_disease
from tools.fertilizer_tool import recommend_fertilizer
from tools.yield_tool import calculate_yield
from tools.weather_tool import get_weather_forecast
from tools.maps_tool import geocode_location
from tools.market_tool import get_market_prices_data
from tools.scheme_tool import search_schemes
from tools.translation_tool import translate_text

# PDF support
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

logger = logging.getLogger("AgriSahayak.Routes")
router = APIRouter()

# Schema inputs
from pydantic import BaseModel

class ChatRequest(BaseModel):
    query: str
    session_id: str
    language: Optional[str] = "en"

class FertilizerRequest(BaseModel):
    crop: str
    soil_type: str
    n: float
    p: float
    k: float
    moisture: float
    weather_rain_prob: Optional[int] = 0

class YieldRequest(BaseModel):
    crop: str
    area: float
    rainfall: float
    temperature: float
    soil_type: Optional[str] = "Loamy"

class TranslationRequest(BaseModel):
    text: str
    target_lang: str
    source_lang: Optional[str] = "en"

class ReportRequest(BaseModel):
    session_id: str
    format: str  # pdf, csv, json

@router.post("/chat")
async def chat_endpoint(req: ChatRequest, db: Session = Depends(get_db)):
    """Orchestrates multi-agent conversation workflow using Google ADK graph."""
    try:
        orchestrator = WorkflowOrchestrator(db)
        result = await orchestrator.run_chat_workflow(
            query=req.query,
            session_id=req.session_id,
            language=req.language
        )
        return result
    except Exception as e:
        logger.error(f"Chat workflow error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/predict-disease")
async def predict_disease_endpoint(
    crop: str = Form(...),
    session_id: Optional[str] = Form(None),
    image: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Diagnoses crop leaves via upload and logs results to SQLite repository."""
    try:
        image_bytes = await image.read()
        
        # Call disease diagnosis tool
        result = diagnose_plant_disease(image_bytes, crop)
        
        if result.get("success"):
            # Log this detection to the database
            repo = SqliteRepository(db)
            repo.log_disease_detection(
                crop=crop,
                disease_name=result["disease_name"],
                confidence=result["confidence"],
                details=result,
                session_id=session_id,
                image_path=image.filename
            )
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Diagnosis failed."))
    except Exception as e:
        logger.error(f"Disease prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/fertilizer")
def fertilizer_endpoint(req: FertilizerRequest):
    """Calculates soil deficits and targets appropriate fertilizer ratios."""
    try:
        res = recommend_fertilizer(
            crop=req.crop,
            soil_type=req.soil_type,
            n=req.n,
            p=req.p,
            k=req.k,
            moisture=req.moisture,
            weather_rain_prob=req.weather_rain_prob
        )
        return res
    except Exception as e:
        logger.error(f"Fertilizer endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/yield")
def yield_endpoint(req: YieldRequest, db: Session = Depends(get_db)):
    """Predicts production yields and logs queries."""
    try:
        res = calculate_yield(
            crop=req.crop,
            area=req.area,
            rainfall=req.rainfall,
            temp=req.temperature,
            soil_type=req.soil_type
        )
        
        # Log yield prediction
        repo = SqliteRepository(db)
        repo.log_yield_prediction(
            crop=req.crop,
            area=req.area,
            rainfall=req.rainfall,
            temperature=req.temperature,
            predicted_yield=res["total_predicted_production"],
            confidence=res["confidence_score"],
            soil_type=req.soil_type
        )
        return res
    except Exception as e:
        logger.error(f"Yield prediction endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/weather")
def weather_endpoint(
    location: Optional[str] = Query(None),
    lat: Optional[float] = Query(None),
    lon: Optional[float] = Query(None)
):
    """Retrieves coordinates and returns current weather conditions and forecasts."""
    try:
        if location:
            geo = geocode_location(location)
            if not geo["success"]:
                raise HTTPException(status_code=400, detail=f"Location '{location}' not found.")
            lat = geo["lat"]
            lon = geo["lon"]
        
        if lat is None or lon is None:
            raise HTTPException(status_code=400, detail="Provide location name or both lat and lon.")
            
        weather = get_weather_forecast(lat, lon)
        return weather
    except Exception as e:
        logger.error(f"Weather endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/market")
def market_endpoint(
    commodity: str = Query("rice"),
    state: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Retrieves mandi index rates and updates local repository caches."""
    try:
        market_res = get_market_prices_data(commodity, state)
        
        # Save records to repository
        repo = SqliteRepository(db)
        repo.cache_market_prices(market_res["mandis"])
        
        return market_res
    except Exception as e:
        logger.error(f"Market endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/schemes")
def schemes_endpoint(query: Optional[str] = Query("")):
    """Queries agricultural development benefits."""
    try:
        res = search_schemes(query)
        return res
    except Exception as e:
        logger.error(f"Schemes endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/translate")
def translate_endpoint(req: TranslationRequest):
    """Direct translating support service."""
    try:
        res = translate_text(req.text, req.target_lang, req.source_lang)
        return {"translated_text": res}
    except Exception as e:
        logger.error(f"Translation endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/report")
def report_endpoint(req: ReportRequest, db: Session = Depends(get_db)):
    """Generates structured CSV, JSON, or PDF summary advisories based on chat history."""
    repo = SqliteRepository(db)
    history = repo.get_chat_history(req.session_id)
    
    if not history:
        raise HTTPException(status_code=404, detail="No conversation history found for this session ID.")

    fmt = req.format.strip().lower()
    
    if fmt == "json":
        return JSONResponse(content={"session_id": req.session_id, "conversations": history})
        
    elif fmt == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Role", "Content", "Language", "Timestamp"])
        for chat in history:
            writer.writerow([chat["role"], chat["content"], chat["language"], chat["timestamp"]])
        
        output.seek(0)
        return StreamingResponse(
            io.BytesIO(output.getvalue().encode("utf-8")),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=AgriSahayak_Report_{req.session_id}.csv"}
        )
        
    elif fmt == "pdf":
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=50, leftMargin=50, topMargin=50, bottomMargin=50)
        styles = getSampleStyleSheet()
        
        # Custom color styles
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor("#2E7D32"), # Forest Green
            spaceAfter=15
        )
        body_style = ParagraphStyle(
            'BodyStyle',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            spaceAfter=10
        )
        meta_style = ParagraphStyle(
            'MetaStyle',
            parent=styles['Italic'],
            fontSize=8,
            textColor=colors.grey
        )
        
        elements = []
        elements.append(Paragraph("AgriSahayak - Farmer Advisory Report", title_style))
        elements.append(Paragraph(f"Generated on: {history[-1]['timestamp']}", meta_style))
        elements.append(Spacer(1, 15))
        
        data = [["Timeline", "Speaker", "Advisory Statement / Query"]]
        for chat in history:
            speaker = "Farmer (User)" if chat["role"] == "user" else "AgriSahayak (AI)"
            # Handle text wrap in cells
            text_p = Paragraph(chat["content"].replace("\n", "<br/>"), body_style)
            time_str = chat["timestamp"].split("T")[0] + " " + chat["timestamp"].split("T")[1][:5]
            data.append([time_str, speaker, text_p])
            
        t = Table(data, colWidths=[90, 90, 320])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#81C784")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BOTTOMPADDING', (0,0), (-1,0), 8),
            ('GRID', (0,0), (-1,-1), 0.5, colors.lightgrey),
            ('BACKGROUND', (0,1), (-1,-1), colors.HexColor("#F1F8E9")),
        ]))
        
        elements.append(t)
        doc.build(elements)
        buffer.seek(0)
        
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=AgriSahayak_Report_{req.session_id}.pdf"}
        )
        
    else:
        raise HTTPException(status_code=400, detail="Invalid format. Supported options: pdf, csv, json")
