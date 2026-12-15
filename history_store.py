"""
SQLite Persistence Layer for Bird Identification Analysis History
=================================================================
Stores structured analysis results locally without saving uploaded user images
permanently on disk.
"""

from collections import Counter
from contextlib import contextmanager
import datetime
import json
import os
import sqlite3
import uuid
from typing import Any, Dict, Iterator, List, Optional


DEFAULT_DB_PATH = os.path.join("data", "analysis_history.db")


@contextmanager
def _get_connection(db_path: str = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """Create the analysis_history table if it does not yet exist."""
    with _get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_history (
                analysis_id TEXT PRIMARY KEY,
                analyzed_at TEXT NOT NULL,
                filename TEXT NOT NULL,
                image_dimensions TEXT NOT NULL,
                file_size_bytes INTEGER NOT NULL DEFAULT 0,
                predicted_species TEXT NOT NULL,
                scientific_name TEXT NOT NULL DEFAULT '',
                confidence REAL NOT NULL DEFAULT 0.0,
                confidence_percent TEXT NOT NULL DEFAULT '0.0%',
                confidence_status TEXT NOT NULL,
                detection_status TEXT NOT NULL,
                bird_detected INTEGER NOT NULL DEFAULT 0,
                is_uncertain INTEGER NOT NULL DEFAULT 1,
                bird_count INTEGER NOT NULL DEFAULT 0,
                status_message TEXT NOT NULL DEFAULT '',
                species_description TEXT NOT NULL DEFAULT '',
                bounding_boxes_json TEXT NOT NULL DEFAULT '[]',
                top_predictions_json TEXT NOT NULL DEFAULT '[]'
            )
            """
        )
        conn.commit()


def generate_analysis_id() -> str:
    """Generate a concise, unique analysis identifier."""
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    suffix = uuid.uuid4().hex[:5].upper()
    return f"AV-{stamp}-{suffix}"


def classify_confidence_status(
    bird_detected: bool,
    detection_status: str,
    is_uncertain: bool,
    confidence: float,
) -> str:
    """Derive a human-readable confidence / rejection status label."""
    if detection_status == "NO_BIRD" or (not bird_detected and detection_status != "UNCERTAIN_BIRD"):
        return "Rejected (No Bird Detected)"
    if detection_status == "UNCERTAIN_BIRD":
        return "Uncertain Bird Detection"
    if is_uncertain:
        return "Uncertain / Unsupported Species"
    if confidence >= 0.80:
        return "High Confidence"
    if confidence >= 0.60:
        return "Moderate Confidence"
    return "Verified (Threshold Met)"


def save_analysis_record(
    record: Dict[str, Any],
    db_path: str = DEFAULT_DB_PATH,
) -> str:
    """Insert an analysis result record into SQLite and return its analysis_id."""
    init_db(db_path)
    analysis_id = record.get("analysis_id") or generate_analysis_id()
    analyzed_at = record.get("analyzed_at") or datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with _get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO analysis_history (
                analysis_id, analyzed_at, filename, image_dimensions, file_size_bytes,
                predicted_species, scientific_name, confidence, confidence_percent,
                confidence_status, detection_status, bird_detected, is_uncertain,
                bird_count, status_message, species_description,
                bounding_boxes_json, top_predictions_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                analysis_id,
                analyzed_at,
                str(record.get("filename", "unknown")),
                str(record.get("image_dimensions", "Unknown")),
                int(record.get("file_size_bytes", 0)),
                str(record.get("predicted_species", "Unknown")),
                str(record.get("scientific_name", "")),
                float(record.get("confidence", 0.0)),
                str(record.get("confidence_percent", "0.0%")),
                str(record.get("confidence_status", "Unknown")),
                str(record.get("detection_status", "UNKNOWN")),
                1 if record.get("bird_detected", False) else 0,
                1 if record.get("is_uncertain", True) else 0,
                int(record.get("bird_count", 0)),
                str(record.get("status_message", "")),
                str(record.get("species_description", "")),
                json.dumps(record.get("bounding_boxes", [])),
                json.dumps(record.get("top_predictions", [])),
            ),
        )
        conn.commit()
    return analysis_id


def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    item = dict(row)
    item["bird_detected"] = bool(item.get("bird_detected", 0))
    item["is_uncertain"] = bool(item.get("is_uncertain", 1))
    # Compatibility keys for biodiversity.compute_biodiversity_dataframe
    item["species"] = item.get("predicted_species", "")
    item["timestamp"] = item.get("analyzed_at", "")
    try:
        item["bounding_boxes"] = json.loads(item.get("bounding_boxes_json") or "[]")
    except Exception:
        item["bounding_boxes"] = []
    try:
        item["top_predictions"] = json.loads(item.get("top_predictions_json") or "[]")
    except Exception:
        item["top_predictions"] = []
    return item


def get_all_history(db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Fetch all analysis records ordered newest-first."""
    init_db(db_path)
    with _get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM analysis_history ORDER BY analyzed_at DESC, rowid DESC"
        ).fetchall()
    return [_row_to_dict(r) for r in rows]


def search_history(
    query: str = "",
    species_filter: str = "All",
    status_filter: str = "All",
    db_path: str = DEFAULT_DB_PATH,
) -> List[Dict[str, Any]]:
    """Filter analysis history records by keyword, species, and detection status."""
    records = get_all_history(db_path)
    q = query.strip().lower()
    filtered = []
    for rec in records:
        if species_filter != "All" and rec["predicted_species"] != species_filter:
            continue
        if status_filter != "All" and rec["detection_status"] != status_filter:
            continue
        if q:
            haystack = " ".join([
                rec["analysis_id"],
                rec["filename"],
                rec["predicted_species"],
                rec["scientific_name"],
                rec["confidence_status"],
            ]).lower()
            if q not in haystack:
                continue
        filtered.append(rec)
    return filtered


def delete_analysis_record(analysis_id: str, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Delete a single analysis record by its analysis_id."""
    init_db(db_path)
    with _get_connection(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM analysis_history WHERE analysis_id = ?",
            (analysis_id,),
        )
        conn.commit()
        return cur.rowcount > 0


def clear_all_history(db_path: str = DEFAULT_DB_PATH) -> int:
    """Delete all stored analysis records and return the number deleted."""
    init_db(db_path)
    with _get_connection(db_path) as conn:
        cur = conn.execute("DELETE FROM analysis_history")
        conn.commit()
        return cur.rowcount


def get_verified_records(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return records representing confident, confirmed bird identifications."""
    return [
        r for r in records
        if r.get("bird_detected", False) and not r.get("is_uncertain", True)
    ]


def get_dashboard_summary(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute real dashboard summary metrics strictly from stored analysis records."""
    total_images = len(records)
    verified = get_verified_records(records)
    total_bird_detections = sum(max(1, int(r.get("bird_count", 1))) for r in records if r.get("bird_detected", False))

    species_counts = Counter(r["predicted_species"] for r in verified)
    unique_species = len(species_counts)

    avg_confidence = (
        round(sum(float(r.get("confidence", 0.0)) for r in verified) / len(verified), 4)
        if verified else 0.0
    )

    if species_counts:
        top_sp, top_cnt = species_counts.most_common(1)[0]
    else:
        top_sp, top_cnt = "N/A", 0

    return {
        "total_images_analyzed": total_images,
        "total_bird_detections": total_bird_detections,
        "verified_identifications": len(verified),
        "unique_species_identified": unique_species,
        "average_confidence": avg_confidence,
        "average_confidence_percent": f"{avg_confidence * 100:.1f}%" if verified else "N/A",
        "most_frequent_species": top_sp,
        "most_frequent_count": top_cnt,
        "species_counts": dict(species_counts),
    }
