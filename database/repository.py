from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import datetime
from sqlalchemy.orm import Session

from database.db import (
    ConversationHistory,
    DiseaseDetectionLog,
    YieldPredictionLog,
    MarketPriceCache,
)


def _utc_now() -> datetime.datetime:
    """Return timezone-aware UTC timestamp (replaces deprecated utcnow)."""
    return datetime.datetime.now(datetime.timezone.utc)


class IRepository(ABC):
    """Abstract interface repository to comply with dependency inversion principles."""

    @abstractmethod
    def save_chat_message(
        self,
        session_id: str,
        role: str,
        content: str,
        language: str,
        agent_used: Optional[str] = None,
    ) -> Any:
        pass

    @abstractmethod
    def get_chat_history(self, session_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def log_disease_detection(
        self,
        crop: str,
        disease_name: str,
        confidence: float,
        details: Dict[str, Any],
        session_id: Optional[str] = None,
        image_path: Optional[str] = None,
    ) -> Any:
        pass

    @abstractmethod
    def get_recent_disease_detections(self, limit: int = 10) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def log_yield_prediction(
        self,
        crop: str,
        area: float,
        rainfall: float,
        temperature: float,
        predicted_yield: float,
        confidence: float,
        soil_type: Optional[str] = None,
    ) -> Any:
        pass

    @abstractmethod
    def get_recent_yield_predictions(self, limit: int = 10) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def cache_market_prices(self, price_records: List[Dict[str, Any]]) -> None:
        pass

    @abstractmethod
    def get_market_prices(
        self, commodity: Optional[str] = None, state: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        pass


class SqliteRepository(IRepository):
    """SQLite implementation of the repository interface."""

    def __init__(self, db_session: Session):
        self.db = db_session

    def save_chat_message(
        self,
        session_id: str,
        role: str,
        content: str,
        language: str,
        agent_used: Optional[str] = None,
    ) -> ConversationHistory:
        msg = ConversationHistory(
            session_id=session_id,
            role=role,
            content=content,
            language=language,
            agent_used=agent_used,
            timestamp=_utc_now(),
        )
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        return msg

    def get_chat_history(self, session_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        records = (
            self.db.query(ConversationHistory)
            .filter(ConversationHistory.session_id == session_id)
            .order_by(ConversationHistory.timestamp.asc())
            .limit(limit)
            .all()
        )
        return [
            {
                "role": r.role,
                "content": r.content,
                "language": r.language,
                "agent_used": r.agent_used,
                "timestamp": r.timestamp.isoformat(),
            }
            for r in records
        ]

    def log_disease_detection(
        self,
        crop: str,
        disease_name: str,
        confidence: float,
        details: Dict[str, Any],
        session_id: Optional[str] = None,
        image_path: Optional[str] = None,
    ) -> DiseaseDetectionLog:
        record = DiseaseDetectionLog(
            session_id=session_id,
            crop=crop.title(),
            disease_name=disease_name,
            confidence=confidence,
            image_path=image_path,
            details=details,
            timestamp=_utc_now(),
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def get_recent_disease_detections(self, limit: int = 10) -> List[Dict[str, Any]]:
        records = (
            self.db.query(DiseaseDetectionLog)
            .order_by(DiseaseDetectionLog.timestamp.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "id": r.id,
                "crop": r.crop,
                "disease_name": r.disease_name,
                "confidence": r.confidence,
                "image_path": r.image_path,
                "details": r.details,
                "timestamp": r.timestamp.isoformat(),
            }
            for r in records
        ]

    def log_yield_prediction(
        self,
        crop: str,
        area: float,
        rainfall: float,
        temperature: float,
        predicted_yield: float,
        confidence: float,
        soil_type: Optional[str] = None,
    ) -> YieldPredictionLog:
        record = YieldPredictionLog(
            crop=crop.title(),
            area=area,
            rainfall=rainfall,
            temperature=temperature,
            soil_type=soil_type,
            predicted_yield=predicted_yield,
            confidence=confidence,
            timestamp=_utc_now(),
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def get_recent_yield_predictions(self, limit: int = 10) -> List[Dict[str, Any]]:
        records = (
            self.db.query(YieldPredictionLog)
            .order_by(YieldPredictionLog.timestamp.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "id": r.id,
                "crop": r.crop,
                "area": r.area,
                "rainfall": r.rainfall,
                "temperature": r.temperature,
                "soil_type": r.soil_type,
                "predicted_yield": r.predicted_yield,
                "confidence": r.confidence,
                "timestamp": r.timestamp.isoformat(),
            }
            for r in records
        ]

    def cache_market_prices(self, price_records: List[Dict[str, Any]]) -> None:
        # Simple upsert logic
        for record in price_records:
            existing = (
                self.db.query(MarketPriceCache)
                .filter(
                    MarketPriceCache.commodity == record["commodity"],
                    MarketPriceCache.market_name == record["market_name"],
                    MarketPriceCache.state == record["state"],
                )
                .first()
            )
            if existing:
                existing.min_price = record["min_price"]
                existing.max_price = record["max_price"]
                existing.modal_price = record["modal_price"]
                existing.predicted_next_month_price = record.get(
                    "predicted_next_month_price"
                )
                existing.updated_date = _utc_now()
            else:
                db_record = MarketPriceCache(
                    commodity=record["commodity"],
                    market_name=record["market_name"],
                    state=record["state"],
                    min_price=record["min_price"],
                    max_price=record["max_price"],
                    modal_price=record["modal_price"],
                    predicted_next_month_price=record.get("predicted_next_month_price"),
                    price_unit=record.get("price_unit", "INR/Quintal"),
                    updated_date=_utc_now(),
                )
                self.db.add(db_record)
        self.db.commit()

    def get_market_prices(
        self, commodity: Optional[str] = None, state: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        query = self.db.query(MarketPriceCache)
        if commodity:
            query = query.filter(MarketPriceCache.commodity.ilike(f"%{commodity}%"))
        if state:
            query = query.filter(MarketPriceCache.state.ilike(f"%{state}%"))

        records = query.order_by(MarketPriceCache.commodity.asc()).all()
        return [
            {
                "commodity": r.commodity,
                "market_name": r.market_name,
                "state": r.state,
                "min_price": r.min_price,
                "max_price": r.max_price,
                "modal_price": r.modal_price,
                "predicted_next_month_price": r.predicted_next_month_price,
                "price_unit": r.price_unit,
                "updated_date": r.updated_date.isoformat(),
            }
            for r in records
        ]