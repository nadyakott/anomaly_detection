from fastapi import HTTPException
import sqlite3
import logging
from datetime import datetime
from typing import Dict, Any
import os
from contextlib import contextmanager


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# In-memory cache for thresholds
threshold_cache = {}

# Database configuration
DATABASE_PATH = os.getenv("DATABASE_PATH", "../anomaly_detection.db")

def get_cache_key(registration_dt: str) -> str:
    """Generate cache key for thresholds"""
    return f"{registration_dt}"


def get_thresholds_from_cache(registration_dt: str) -> Dict:
    """Get thresholds from cache"""
    cache_key = get_cache_key(registration_dt)
    return threshold_cache.get(cache_key)


def set_thresholds_to_cache(registration_dt: str, thresholds: Dict):
    """Set thresholds to cache"""
    cache_key = get_cache_key(registration_dt)
    threshold_cache[cache_key] = thresholds

@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def validate_date_format(date_string: str) -> bool:
    """Validate date format"""
    try:
        datetime.strptime(date_string, '%Y-%m-%d')
        return True
    except ValueError:
        return False


def get_anomaly_thresholds(registration_dt: str) -> Dict[str, Dict[str, Any]]:
    """
    Get anomaly thresholds for all countries on a given date
    Returns dict with country as key and threshold info as value
    """
    if not validate_date_format(registration_dt):
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")

    if threshold_cache.get(registration_dt):
        logger.info(f"Using cached thresholds on {registration_dt}")
        return threshold_cache[registration_dt]

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Query to get thresholds for all countries on the given date
            query = """
            SELECT country, lower_bound, upper_bound, registrations_cnt
            FROM anomaly_thresholds
            WHERE registration_dt = ?
            """

            cursor.execute(query, (registration_dt,))
            rows = cursor.fetchall()

            if not rows:
                logger.warning(f"No threshold data found for date: {registration_dt}")
                return {}

            result = {}
            for row in rows:
                country = row['country']
                thresholds = {
                    'lower_bound': row['lower_bound'],
                    'upper_bound': row['upper_bound'],
                    'registrations_cnt': row['registrations_cnt']
                }
                result[country] = thresholds
                logger.info(f"Cached new thresholds for {country} on {registration_dt}")

            # Cache the thresholds
            set_thresholds_to_cache(registration_dt, result)
            return result

    except sqlite3.Error as e:
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(status_code=500, detail="Database error occurred")
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


def check_anomaly(registrations_cnt: int, lower_bound: float, upper_bound: float) -> bool:
    """Check if registration count is an anomaly"""
    if registrations_cnt > 20:
      return registrations_cnt > upper_bound
    else:
        return False
