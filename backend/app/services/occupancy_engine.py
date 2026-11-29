import math
import datetime
from typing import List, Dict, Any, Optional
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.models import Room, OccupancyRecord, OccupancyAlert


class OccupancyEngine:
    """
    Space Utilization Analytics, Heatmap Builder, and ML Time-Series Occupancy Forecaster.
    """

    def get_current_stats(self, db: Session, facility_id: str = "all") -> Dict[str, Any]:
        query = db.query(Room)
        if facility_id and facility_id.lower() != "all":
            query = query.filter(Room.facility_id == facility_id)
        rooms = query.all()

        total_occupancy = sum(r.current_occupancy for r in rooms)
        total_capacity = sum(r.room_capacity for r in rooms)
        active_visitors = sum(r.visitor_occupancy for r in rooms)
        occupied_rooms = sum(1 for r in rooms if r.current_occupancy > 0)
        overcrowded_rooms = sum(1 for r in rooms if r.current_occupancy > r.room_capacity)
        underutilized_rooms = sum(
            1 for r in rooms
            if r.room_capacity > 0 and (r.current_occupancy / r.room_capacity) < 0.25
        )
        occupancy_rate_pct = round((total_occupancy / total_capacity * 100.0), 1) if total_capacity > 0 else 0.0

        active_alerts_q = db.query(OccupancyAlert).filter(OccupancyAlert.status != "RESOLVED")
        if facility_id and facility_id.lower() != "all":
            active_alerts_q = active_alerts_q.filter(OccupancyAlert.facility_id == facility_id)
        active_alerts_count = active_alerts_q.count()

        return {
            "facility_id": facility_id,
            "total_occupancy": total_occupancy,
            "total_capacity": total_capacity,
            "occupancy_rate_pct": occupancy_rate_pct,
            "active_visitors": active_visitors,
            "total_rooms": len(rooms),
            "occupied_rooms": occupied_rooms,
            "overcrowded_rooms": overcrowded_rooms,
            "underutilized_rooms": underutilized_rooms,
            "active_occupancy_alerts": active_alerts_count,
            "is_simulated": True,
            "last_updated": datetime.datetime.utcnow().isoformat()
        }

    def get_zone_distribution(self, db: Session, facility_id: str = "all") -> List[Dict[str, Any]]:
        query = db.query(Room)
        if facility_id and facility_id.lower() != "all":
            query = query.filter(Room.facility_id == facility_id)
        rooms = query.all()

        zone_map: Dict[str, Dict[str, Any]] = {}
        for r in rooms:
            z = r.zone
            if z not in zone_map:
                zone_map[z] = {
                    "zone": z,
                    "current_occupancy": 0,
                    "total_capacity": 0,
                    "visitor_count": 0,
                    "rooms_count": 0,
                    "overcrowded_count": 0
                }
            zone_map[z]["current_occupancy"] += r.current_occupancy
            zone_map[z]["total_capacity"] += r.room_capacity
            zone_map[z]["visitor_count"] += r.visitor_occupancy
            zone_map[z]["rooms_count"] += 1
            if r.current_occupancy > r.room_capacity:
                zone_map[z]["overcrowded_count"] += 1

        results = []
        for z, item in zone_map.items():
            cap = item["total_capacity"]
            item["utilization_pct"] = round((item["current_occupancy"] / cap * 100.0), 1) if cap > 0 else 0.0
            results.append(item)

        return sorted(results, key=lambda x: x["utilization_pct"], reverse=True)

    def get_space_utilization(self, db: Session, facility_id: str = "all") -> Dict[str, Any]:
        query = db.query(Room)
        if facility_id and facility_id.lower() != "all":
            query = query.filter(Room.facility_id == facility_id)
        rooms = query.all()

        room_items = []
        for r in rooms:
            util_pct = round((r.current_occupancy / r.room_capacity * 100.0), 1) if r.room_capacity > 0 else 0.0
            d = r.to_dict()
            d["utilization_pct"] = util_pct
            room_items.append(d)

        frequently_occupied = sorted(
            [r for r in room_items if r["utilization_pct"] >= 75.0],
            key=lambda x: x["utilization_pct"],
            reverse=True
        )
        underutilized = sorted(
            [r for r in room_items if r["utilization_pct"] < 25.0],
            key=lambda x: x["utilization_pct"]
        )
        overcrowded = sorted(
            [r for r in room_items if r["current_occupancy"] > r["room_capacity"]],
            key=lambda x: x["utilization_pct"],
            reverse=True
        )

        avg_util = round(
            sum(r["utilization_pct"] for r in room_items) / len(room_items), 1
        ) if room_items else 0.0

        return {
            "average_utilization_pct": avg_util,
            "total_rooms": len(room_items),
            "frequently_occupied_rooms": frequently_occupied,
            "underutilized_spaces": underutilized,
            "overcrowded_rooms": overcrowded,
            "zone_distribution": self.get_zone_distribution(db, facility_id),
            "rooms": sorted(room_items, key=lambda x: x["utilization_pct"], reverse=True)
        }

    def get_heatmap_data(self, db: Session, facility_id: str = "all") -> Dict[str, Any]:
        query = db.query(Room)
        if facility_id and facility_id.lower() != "all":
            query = query.filter(Room.facility_id == facility_id)
        rooms = query.order_by(Room.facility_id, Room.floor, Room.room_id).all()

        floors_map: Dict[str, List[Dict[str, Any]]] = {}
        for r in rooms:
            util = round((r.current_occupancy / r.room_capacity * 100.0), 1) if r.room_capacity > 0 else 0.0
            if r.current_occupancy == 0:
                level = "empty"
            elif util > 100.0:
                level = "overcrowded"
            elif util >= 80.0:
                level = "high"
            elif util >= 40.0:
                level = "moderate"
            else:
                level = "low"

            key = f"{r.facility_id} • {r.floor}"
            if key not in floors_map:
                floors_map[key] = []

            floors_map[key].append({
                "room_id": r.room_id,
                "facility_id": r.facility_id,
                "room_name": r.room_name,
                "floor": r.floor,
                "zone": r.zone,
                "room_capacity": r.room_capacity,
                "current_occupancy": r.current_occupancy,
                "visitor_occupancy": r.visitor_occupancy,
                "utilization_pct": util,
                "is_restricted": bool(r.is_restricted),
                "level": level,
                "status": r.status
            })

        floors = [{"group_label": k, "rooms": v} for k, v in floors_map.items()]
        return {
            "facility_id": facility_id,
            "floors": floors,
            "total_rooms": len(rooms),
            "legend": [
                {"level": "empty", "label": "Empty (0%)"},
                {"level": "low", "label": "Low (<40%)"},
                {"level": "moderate", "label": "Optimal (40–79%)"},
                {"level": "high", "label": "High (80–100%)"},
                {"level": "overcrowded", "label": "Overcrowded (>100%)"}
            ]
        }

    def get_historical_trends(self, db: Session, facility_id: str = "all", hours: int = 72) -> List[Dict[str, Any]]:
        cutoff = datetime.datetime.utcnow() - datetime.timedelta(hours=hours)
        query = db.query(
            OccupancyRecord.timestamp,
            func.sum(OccupancyRecord.occupancy_count).label("total_occupancy"),
            func.sum(OccupancyRecord.visitor_count).label("total_visitors")
        ).filter(OccupancyRecord.timestamp >= cutoff)

        if facility_id and facility_id.lower() != "all":
            query = query.filter(OccupancyRecord.facility_id == facility_id)

        rows = query.group_by(OccupancyRecord.timestamp).order_by(OccupancyRecord.timestamp.asc()).all()
        return [
            {
                "timestamp": r.timestamp.isoformat(),
                "label": r.timestamp.strftime("%m/%d %H:%M"),
                "occupancy": int(r.total_occupancy or 0),
                "visitors": int(r.total_visitors or 0)
            }
            for r in rows
        ]

    def _build_features(self, df: pd.DataFrame) -> pd.DataFrame:
        feats = pd.DataFrame(index=df.index)
        hours = df["timestamp"].dt.hour
        dows = df["timestamp"].dt.day_of_week
        feats["hour_sin"] = np.sin(2 * np.pi * hours / 24.0)
        feats["hour_cos"] = np.cos(2 * np.pi * hours / 24.0)
        feats["dow_sin"] = np.sin(2 * np.pi * dows / 7.0)
        feats["dow_cos"] = np.cos(2 * np.pi * dows / 7.0)
        feats["is_weekend"] = (dows >= 5).astype(int)
        feats["is_business_hour"] = ((hours >= 8) & (hours <= 18) & (dows < 5)).astype(int)
        feats["lag_1h"] = df["occupancy"].shift(1).bfill()
        feats["lag_24h"] = df["occupancy"].shift(24).bfill()
        feats["rolling_mean_24h"] = df["occupancy"].rolling(window=24, min_periods=1).mean()
        return feats

    def forecast_occupancy(self, db: Session, facility_id: str = "all", horizon_hours: int = 24) -> Dict[str, Any]:
        """
        Trains GradientBoostingRegressor on historical hourly occupancy records,
        evaluates strictly on a held-out 20% chronological test split,
        and generates hourly (next 24h) and daily (next 7 days) forecasts.
        """
        query = db.query(
            OccupancyRecord.timestamp,
            func.sum(OccupancyRecord.occupancy_count).label("occupancy")
        )
        if facility_id and facility_id.lower() != "all":
            query = query.filter(OccupancyRecord.facility_id == facility_id)

        rows = query.group_by(OccupancyRecord.timestamp).order_by(OccupancyRecord.timestamp.asc()).all()
        if len(rows) < 48:
            return {
                "status": "insufficient_data",
                "message": "At least 48 hourly records are required for time-series forecasting.",
                "evaluation_metrics": None,
                "hourly_forecast": [],
                "daily_forecast": []
            }

        df = pd.DataFrame([{"timestamp": r.timestamp, "occupancy": float(r.occupancy or 0)} for r in rows])
        df = df.sort_values("timestamp").reset_index(drop=True)

        X = self._build_features(df)
        y = df["occupancy"].values

        split_idx = max(24, int(len(df) * 0.80))
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]

        model = GradientBoostingRegressor(
            n_estimators=120,
            learning_rate=0.08,
            max_depth=4,
            random_state=42
        )
        model.fit(X_train, y_train)
        y_pred_test = np.maximum(0, model.predict(X_test))

        mae = float(mean_absolute_error(y_test, y_pred_test))
        rmse = float(np.sqrt(mean_squared_error(y_test, y_pred_test)))
        r2 = float(r2_score(y_test, y_pred_test))
        total_actual = float(np.sum(np.abs(y_test)))
        wape = (float(np.sum(np.abs(y_test - y_pred_test))) / total_actual) if total_actual > 0 else 0.0
        accuracy_pct = round(max(0.0, (1.0 - wape) * 100.0), 2)

        # Refit on full history for future forecasting
        model.fit(X, y)

        # Recursive multi-step forecast up to 7 days (168 hours)
        max_steps = max(horizon_hours, 168)
        history_vals = list(y[-48:])
        last_ts = df["timestamp"].iloc[-1]

        future_hourly_all = []
        for step in range(1, max_steps + 1):
            next_ts = last_ts + datetime.timedelta(hours=step)
            h = next_ts.hour
            d = next_ts.weekday()
            lag_1h = history_vals[-1]
            lag_24h = history_vals[-24] if len(history_vals) >= 24 else history_vals[0]
            rolling_24 = float(np.mean(history_vals[-24:]))

            row_feat = pd.DataFrame([{
                "hour_sin": math.sin(2 * math.pi * h / 24.0),
                "hour_cos": math.cos(2 * math.pi * h / 24.0),
                "dow_sin": math.sin(2 * math.pi * d / 7.0),
                "dow_cos": math.cos(2 * math.pi * d / 7.0),
                "is_weekend": int(d >= 5),
                "is_business_hour": int((8 <= h <= 18) and (d < 5)),
                "lag_1h": lag_1h,
                "lag_24h": lag_24h,
                "rolling_mean_24h": rolling_24
            }])
            pred_val = max(0.0, float(model.predict(row_feat)[0]))
            history_vals.append(pred_val)
            margin = max(2.0, rmse * 1.25)

            future_hourly_all.append({
                "timestamp": next_ts.isoformat(),
                "label": next_ts.strftime("%H:%M"),
                "day_label": next_ts.strftime("%a %m/%d"),
                "date": next_ts.strftime("%Y-%m-%d"),
                "predicted_occupancy": int(round(pred_val)),
                "lower_bound": max(0, int(round(pred_val - margin))),
                "upper_bound": int(round(pred_val + margin))
            })

        hourly_forecast = future_hourly_all[:horizon_hours]

        # Aggregate daily forecast (next 7 days)
        daily_map: Dict[str, List[int]] = {}
        for item in future_hourly_all[:168]:
            dt_str = item["date"]
            if dt_str not in daily_map:
                daily_map[dt_str] = []
            daily_map[dt_str].append(item["predicted_occupancy"])

        daily_forecast = []
        for dt_str, vals in list(daily_map.items())[:7]:
            dt_obj = datetime.datetime.strptime(dt_str, "%Y-%m-%d")
            daily_forecast.append({
                "date": dt_str,
                "day_label": dt_obj.strftime("%a %b %d"),
                "peak_occupancy": max(vals),
                "avg_occupancy": int(round(sum(vals) / len(vals))),
                "min_occupancy": min(vals)
            })

        return {
            "status": "success",
            "facility_id": facility_id,
            "model_name": "GradientBoostingRegressor (Cyclical + Lag Time-Series)",
            "evaluation_metrics": {
                "accuracy_pct": accuracy_pct,
                "mae": round(mae, 2),
                "rmse": round(rmse, 2),
                "r2_score": round(r2, 4),
                "train_samples": len(X_train),
                "test_samples": len(X_test),
                "evaluation_method": "Chronological 80/20 Holdout Split (WAPE Accuracy = 1 - MAE/Mean)"
            },
            "hourly_forecast": hourly_forecast,
            "daily_forecast": daily_forecast
        }


occupancy_engine = OccupancyEngine()
