import logging
import io
import csv
import os
from pathlib import Path
from typing import Optional
from xml.sax.saxutils import escape as xml_escape

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Query
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database.db import get_db
from database.repository import SqliteRepository
from workflows.orchestrator import WorkflowOrchestrator
from tools.disease_tool import diagnose_plant_disease
from tools.fertilizer_tool import recommend_fertilizer
from tools.yield_tool import calculate_yield
from tools.weather_tool import get_weather_forecast
from tools.maps_tool import geocode_location, get_leaflet_config
from tools.market_tool import get_market_prices_data
from tools.scheme_tool import search_schemes
from tools.translation_tool import translate_text

# PDF support
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

logger = logging.getLogger("AgriSahayak.Routes")
router = APIRouter()

# Upload validation constants
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}

# Register a Unicode TTF font for non-Latin scripts if available on the host
_UNICODE_FONT_NAME = "Helvetica"
_FONT_CANDIDATES = [
    os.path.join("assets", "fonts", "NotoSans-Regular.ttf"),
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
for _font_path in _FONT_CANDIDATES:
    if os.path.isfile(_font_path):
        try:
            pdfmetrics.registerFont(TTFont("AgriUnicode", _font_path))
            _UNICODE_FONT_NAME = "AgriUnicode"
            logger.info(f"Registered Unicode PDF font: {_font_path}")
            break
        except Exception as _font_err:
            logger.warning(f"Failed to register font {_font_path}: {_font_err}")


# Schema inputs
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
            language=req.language or "en",
        )
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat workflow error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/predict-disease")
async def predict_disease_endpoint(
    crop: str = Form(...),
    session_id: Optional[str] = Form(None),
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Diagnoses crop leaves via upload and logs results to SQLite repository."""
    try:
        if image.content_type not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Unsupported image type '{image.content_type}'. "
                    f"Allowed types: {', '.join(sorted(ALLOWED_IMAGE_TYPES))}."
                ),
            )

        # Read at most MAX_IMAGE_SIZE_BYTES + 1 bytes to enforce upload limit safely
        image_bytes = await image.read(MAX_IMAGE_SIZE_BYTES + 1)
        if not image_bytes:
            raise HTTPException(status_code=400, detail="Uploaded image file is empty.")
        if len(image_bytes) > MAX_IMAGE_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Image file exceeds the maximum allowed size of 5 MB.",
            )

        result = diagnose_plant_disease(image_bytes, crop)

        if result.get("success"):
            safe_filename = Path(image.filename).name if image.filename else None
            repo = SqliteRepository(db)
            repo.log_disease_detection(
                crop=crop,
                disease_name=result["disease_name"],
                confidence=result["confidence"],
                details=result,
                session_id=session_id,
                image_path=safe_filename,
            )
            return result
        else:
            raise HTTPException(
                status_code=400,
                detail=result.get("error", "Diagnosis failed."),
            )
    except HTTPException:
        raise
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
            weather_rain_prob=req.weather_rain_prob,
        )
        return res
    except HTTPException:
        raise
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
            soil_type=req.soil_type,
        )

        repo = SqliteRepository(db)
        repo.log_yield_prediction(
            crop=req.crop,
            area=req.area,
            rainfall=req.rainfall,
            temperature=req.temperature,
            predicted_yield=res["total_predicted_production"],
            confidence=res["confidence_score"],
            soil_type=req.soil_type,
        )
        return res
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Yield prediction endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/weather")
def weather_endpoint(
    location: Optional[str] = Query(None),
    lat: Optional[float] = Query(None),
    lon: Optional[float] = Query(None),
):
    """Retrieves coordinates and returns current weather conditions, forecast, and Leaflet config."""
    try:
        leaflet_meta = None
        formatted_address = None
        location_name = None
        if location:
            geo = geocode_location(location)
            if not geo.get("success"):
                raise HTTPException(
                    status_code=400, detail=f"Location '{location}' not found."
                )
            lat = geo["lat"]
            lon = geo["lon"]
            leaflet_meta = geo.get("leaflet")
            formatted_address = geo.get("formatted_address")
            location_name = geo.get("name")

        if lat is None or lon is None:
            raise HTTPException(
                status_code=400,
                detail="Provide location name or both lat and lon.",
            )

        weather = get_weather_forecast(lat, lon)
        if formatted_address:
            weather["formatted_address"] = formatted_address
        if location_name:
            weather["location_name"] = location_name
        weather["leaflet"] = leaflet_meta or get_leaflet_config(lat, lon, formatted_address)
        return weather
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Weather endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/map-config")
def map_config_endpoint(location: Optional[str] = Query(None)):
    """Returns OpenStreetMap + Leaflet tile configuration and optional geocoded coordinates."""
    try:
        if location:
            return geocode_location(location)
        return {"success": True, "leaflet": get_leaflet_config()}
    except Exception as e:
        logger.error(f"Map config endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/market")
def market_endpoint(
    commodity: str = Query("rice"),
    state: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Retrieves mandi index rates and updates local repository caches."""
    try:
        market_res = get_market_prices_data(commodity, state)

        mandis = market_res.get("mandis") or []
        if mandis:
            repo = SqliteRepository(db)
            repo.cache_market_prices(mandis)

        return market_res
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Market endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/schemes")
def schemes_endpoint(query: Optional[str] = Query("")):
    """Queries agricultural development benefits."""
    try:
        return search_schemes(query)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Schemes endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/translate")
def translate_endpoint(req: TranslationRequest):
    """Direct translating support service."""
    try:
        res = translate_text(req.text, req.target_lang, req.source_lang)
        return {"translated_text": res}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Translation endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def _build_report_response(session_id: str, fmt: str, db: Session):
    """Shared report builder for POST /report and GET /report/{session_id}."""
    repo = SqliteRepository(db)
    history = repo.get_chat_history(session_id)

    if not history:
        raise HTTPException(
            status_code=404,
            detail="No conversation history found for this session ID.",
        )

    fmt_clean = fmt.strip().lower()

    if fmt_clean == "json":
        return JSONResponse(content={"session_id": session_id, "conversations": history})

    if fmt_clean == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Role", "Content", "Language", "Timestamp"])
        for chat in history:
            writer.writerow(
                [chat["role"], chat["content"], chat["language"], chat["timestamp"]]
            )

        output.seek(0)
        return StreamingResponse(
            io.BytesIO(output.getvalue().encode("utf-8")),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=AgriSahayak_Report_{session_id}.csv"
            },
        )

    if fmt_clean == "pdf":
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=50,
            leftMargin=50,
            topMargin=50,
            bottomMargin=50,
        )
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "TitleStyle",
            parent=styles["Heading1"],
            fontName=_UNICODE_FONT_NAME,
            fontSize=24,
            textColor=colors.HexColor("#2E7D32"),  # Forest Green
            spaceAfter=15,
        )
        body_style = ParagraphStyle(
            "BodyStyle",
            parent=styles["Normal"],
            fontName=_UNICODE_FONT_NAME,
            fontSize=10,
            leading=14,
            spaceAfter=10,
        )
        meta_style = ParagraphStyle(
            "MetaStyle",
            parent=styles["Italic"],
            fontName=_UNICODE_FONT_NAME,
            fontSize=8,
            textColor=colors.grey,
        )

        elements = [
            Paragraph("AgriSahayak - Farmer Advisory Report", title_style),
            Paragraph(
                f"Generated on: {xml_escape(str(history[-1]['timestamp']))}",
                meta_style,
            ),
            Spacer(1, 15),
        ]

        data = [["Timeline", "Speaker", "Advisory Statement / Query"]]
        for chat in history:
            speaker = "Farmer (User)" if chat["role"] == "user" else "AgriSahayak (AI)"
            # Escape XML/HTML special characters before turning newlines into <br/>
            safe_content = xml_escape(str(chat.get("content", ""))).replace("\n", "<br/>")
            text_p = Paragraph(safe_content, body_style)

            ts = str(chat.get("timestamp", ""))
            if "T" in ts:
                date_part, time_part = ts.split("T", 1)
                time_str = f"{date_part} {time_part[:5]}"
            else:
                time_str = ts

            data.append([time_str, speaker, text_p])

        t = Table(data, colWidths=[90, 90, 320])
        t.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#81C784")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTNAME", (0, 0), (-1, -1), _UNICODE_FONT_NAME),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F1F8E9")),
            ])
        )
        elements.append(t)
        doc.build(elements)
        buffer.seek(0)

        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=AgriSahayak_Report_{session_id}.pdf"
            },
        )

    raise HTTPException(
        status_code=400,
        detail="Invalid format. Supported options: pdf, csv, json",
    )


@router.post("/report")
def report_endpoint(req: ReportRequest, db: Session = Depends(get_db)):
    """Generates structured CSV, JSON, or PDF summary advisories based on chat history."""
    return _build_report_response(req.session_id, req.format, db)


@router.get("/report/{session_id}")
def report_download_endpoint(
    session_id: str,
    format: str = Query("pdf"),
    db: Session = Depends(get_db),
):
    """Downloadable GET variant for browser/API report exports."""
    return _build_report_response(session_id, format, db)