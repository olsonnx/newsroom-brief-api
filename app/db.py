import json
import sqlite3
from app.schemas import BriefAnalysis

DB_PATH = "briefs.db"

def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db() -> None:
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS briefs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                source_name TEXT NOT NULL,
                raw_text TEXT NOT NULL,
                headline TEXT NOT NULL,
                radio_lead TEXT NOT NULL,
                category TEXT NOT NULL,
                priority INTEGER NOT NULL,
                key_facts TEXT NOT NULL,
                extracted_numbers TEXT NOT NULL,
                missing_info_or_pr_flags TEXT NOT NULL,
                latency_ms INTEGER NOT NULL
            )
        """)
        
def save_brief(source_name: str, raw_text: str, analysis: BriefAnalysis, latency_ms: int) -> int:
    with _get_conn() as conn:
        cursor = conn.execute(
            """
            INSERT INTO briefs (
                source_name, raw_text, headline, radio_lead, category, priority, key_facts, extracted_numbers, missing_info_or_pr_flags, latency_ms) VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            (
              source_name, raw_text, analysis.headline, analysis.radio_lead, analysis.category, analysis.priority, json.dumps(analysis.key_facts, ensure_ascii=False), json.dumps(analysis.extracted_numbers, ensure_ascii=False), json.dumps(analysis.missing_info_or_pr_flags, ensure_ascii=False), latency_ms  
            )  
        )
        return cursor.lastrowid
    
def list_briefs(limit: int = 20, min_priority: int = 1) -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, created_at, source_name, headline, category, priority, latency_ms FROM briefs WHERE priority >= ? ORDER BY id DESC LIMIT ?
            """,
            (min_priority, limit),).fetchall()
        return [dict(row) for row in rows]
    
def get_stats() -> dict:
    with _get_conn() as conn:
        summary = conn.execute(
            """
            SELECT COUNT (*) AS total,
            ROUND(AVG(latency_ms), 1) AS avg_latency_ms,
            ROUND(AVG(priority), 2) AS avg_priority FROM briefs
            """ 
        ).fetchone()
        
        by_cat = conn.execute(
            """
            SELECT category, COUNT (*) as count FROM briefs GROUP BY category ORDER BY count DESC
            """
        ).fetchall()
            
        return {
            "total": summary["total"],
            "avg_latency_ms": summary["avg_latency_ms"],
            "avg_priority": summary["avg_priority"],
            "by_category": [dict(row) for row in by_cat]
        }