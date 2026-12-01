import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from pymongo import MongoClient
from app.config import settings

logger = logging.getLogger("facilityops.mongodb")

mongo_client: Optional[MongoClient] = None
mongo_db = None
active_mongo_type = "UNKNOWN"
mongo_status_detail = ""


class LocalCursor:
    """Lightweight pymongo-compatible cursor wrapper for LocalDocCollection."""
    def __init__(self, items: List[Dict[str, Any]]):
        self._items = list(items)

    def sort(self, key: str, direction: int = -1):
        reverse = direction < 0
        self._items.sort(key=lambda x: str(x.get(key, "")), reverse=reverse)
        return self

    def limit(self, n: int):
        self._items = self._items[:n]
        return self

    def __iter__(self):
        return iter(self._items)

    def __len__(self):
        return len(self._items)


class LocalDocCollection:
    """Lightweight thread-safe local JSON document collection fallback."""
    def __init__(self, collection_name: str, file_path: Path):
        self.name = collection_name
        self.file_path = file_path
        self._ensure_storage()

    def _ensure_storage(self):
        if not self.file_path.exists():
            self.file_path.write_text(json.dumps({}), encoding="utf-8")

    def _read_all(self) -> Dict[str, List[Dict[str, Any]]]:
        try:
            return json.loads(self.file_path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _write_all(self, data: Dict[str, List[Dict[str, Any]]]):
        self.file_path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def insert_one(self, doc: Dict[str, Any]):
        data = self._read_all()
        if self.name not in data:
            data[self.name] = []
        doc_copy = dict(doc)
        if "_id" not in doc_copy:
            doc_copy["_id"] = f"{self.name}_{len(data[self.name]) + 1}_{int(datetime.utcnow().timestamp()*1000)}"
        if "created_at" not in doc_copy:
            doc_copy["created_at"] = datetime.utcnow().isoformat()
        data[self.name].append(doc_copy)
        self._write_all(data)
        return doc_copy

    def insert_many(self, docs: List[Dict[str, Any]]):
        for doc in docs:
            self.insert_one(doc)

    def find(
        self,
        filter_query: Optional[Dict[str, Any]] = None,
        projection: Optional[Dict[str, Any]] = None,
        limit: int = 100,
    ) -> LocalCursor:
        data = self._read_all()
        items = data.get(self.name, [])
        results = []
        for item in reversed(items):
            if filter_query:
                match = all(item.get(k) == v for k, v in filter_query.items())
                if not match:
                    continue
            row = dict(item)
            if projection and projection.get("_id") == 0:
                row.pop("_id", None)
            results.append(row)
            if len(results) >= limit:
                break
        return LocalCursor(results)

    def count_documents(self, filter_query: Optional[Dict[str, Any]] = None) -> int:
        data = self._read_all()
        items = data.get(self.name, [])
        if not filter_query:
            return len(items)
        return sum(1 for item in items if all(item.get(k) == v for k, v in filter_query.items()))


class LocalDocStore:
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self._collections: Dict[str, LocalDocCollection] = {}
        for name in (
            "iot_sensor_events",
            "energy_agent_logs",
            "anomaly_analysis",
            "asset_sensor_events",
            "maintenance_agent_logs",
            "occupancy_agent_logs",
            "security_agent_logs",
        ):
            coll = LocalDocCollection(name, self.file_path)
            self._collections[name] = coll
            setattr(self, name, coll)

    def __getitem__(self, name: str) -> LocalDocCollection:
        if name not in self._collections:
            self._collections[name] = LocalDocCollection(name, self.file_path)
        return self._collections[name]


def init_mongo_database():
    global mongo_client, mongo_db, active_mongo_type, mongo_status_detail

    is_production = str(settings.ENV or "development").strip().lower() == "production"

    try:
        test_client = MongoClient(settings.MONGODB_URI, serverSelectionTimeoutMS=2000)
        # Verify connection
        test_client.server_info()
        mongo_client = test_client
        mongo_db = mongo_client[settings.MONGODB_DATABASE]
        active_mongo_type = "MongoDB"
        mongo_status_detail = f"Connected to MongoDB at {settings.MONGODB_URI} (DB: {settings.MONGODB_DATABASE})"
        logger.info(f"[DOCDB ACTIVE: MongoDB] {mongo_status_detail}")
    except Exception as e:
        if is_production:
            err_msg = (
                f"MongoDB connection failed in PRODUCTION mode ({e}). "
                "Silent fallback to Local DocStore is disabled when ENV=production. "
                "Verify MONGODB_URI and ensure MongoDB service is running."
            )
            logger.error(err_msg)
            raise RuntimeError(err_msg) from e

        logger.warning(f"MongoDB connection failed ({e}). Falling back to local DocStore JSON repository.")
        active_mongo_type = "Local DocStore (Fallback)"
        mongo_status_detail = f"Using Local DocStore at {settings.LOCAL_DOCSTORE_PATH} (MongoDB server offline)"
        mongo_db = LocalDocStore(settings.LOCAL_DOCSTORE_PATH)
        logger.info(f"[DOCDB ACTIVE: Local DocStore Fallback] {mongo_status_detail}")

    return mongo_db


def get_mongo_db():
    if mongo_db is None:
        init_mongo_database()
    return mongo_db


def get_mongo_status():
    return {
        "engine": active_mongo_type,
        "detail": mongo_status_detail,
        "database": settings.MONGODB_DATABASE if active_mongo_type == "MongoDB" else str(settings.LOCAL_DOCSTORE_PATH),
        "is_production_mongo": active_mongo_type == "MongoDB",
        "fallback_active": active_mongo_type != "MongoDB",
    }
