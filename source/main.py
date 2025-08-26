from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict

from utils import logger, get_db_connection, get_anomaly_thresholds, check_anomaly, threshold_cache

app = FastAPI(
    title="Anomaly Detection API",
    description="API service to detect registration volume anomalies by country",
    version="1.0.0"
)


class AnomalyRequest(BaseModel):
    registration_dt: str


class AnomalyResponse(BaseModel):
    is_anomaly: bool
    registrations_cnt: int

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "Anomaly Detection API is running", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    """Detailed health check"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM anomaly_thresholds")
            count = cursor.fetchone()[0]

        return {
            "status": "healthy",
            "database": "connected",
            "threshold_records": count,
            "cache_size": len(threshold_cache)
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {"status": "unhealthy", "error": str(e)}


@app.post("/check_anomaly")
async def check_anomaly_endpoint(request: AnomalyRequest) -> Dict[str, AnomalyResponse]:
    """
    Check for anomalies in registration data for all countries on a given date
    """
    try:
        logger.info(f"Checking anomalies for date: {request.registration_dt}")

        # Get thresholds for all countries
        thresholds_data = get_anomaly_thresholds(request.registration_dt)

        if not thresholds_data:
            raise HTTPException(
                status_code=404,
                detail=f"No threshold data found for date: {request.registration_dt}"
            )

        result = {}

        for country, threshold_info in thresholds_data.items():
            registrations_cnt = threshold_info['registrations_cnt']
            lower_bound = threshold_info['lower_bound']
            upper_bound = threshold_info['upper_bound']

            is_anomaly = check_anomaly(registrations_cnt, lower_bound, upper_bound)

            result[country] = AnomalyResponse(
                is_anomaly=is_anomaly,
                registrations_cnt=registrations_cnt
            )

            logger.info(f"{country}: registrations={registrations_cnt}, "
                        f"bounds=[{lower_bound}, {upper_bound}], anomaly={is_anomaly}")

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in check_anomaly_endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.delete("/cache/clear")
async def clear_cache():
    """Clear the threshold cache"""
    global threshold_cache
    cache_size = len(threshold_cache)
    threshold_cache.clear()
    logger.info("Cache cleared")
    return {"message": f"Cache cleared. Removed {cache_size} entries."}