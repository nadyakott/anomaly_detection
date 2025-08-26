# Anomaly Detection API
A FastAPI service for detecting registration volume anomalies by country using statistical thresholds based on the 3-sigma rule. Registration systems need to detect unusual spikes in user registrations by country to identify potential issues.

## How It Works

1. **Data Flow**: Client sends POST request with date → Service queries database for thresholds → Compares actual vs expected registrations → Returns anomaly status
2. **Caching**: First request loads thresholds into memory, subsequent requests for same date use cache
3. **Detection Logic**: For each country, if registrations > 20 AND registrations > upper_bound → flagged as anomaly

## Project Structure

```
anomaly_detection/
├── Dockerfile                 # Container configuration
├── requirements.txt           # Python dependencies
├── .dockerignore             # Docker build optimization
├── source/
│   ├── main.py               # FastAPI application
│   ├── utils.py              # Utility functions & database logic
│   ├── anomaly_detection.db  # SQLite database
│   └── sql/                  # SQL scripts
│       ├── anomaly_thresholds_db.sql
│       └── registrations.sql
└── README.md                 # This file
```

## Database Schema

Database contains data for the requested date (try dates between 2025-01-08 and 2025-02-01)

### SQL scripts
1. sql/registrations.sql - At first generates synthetic data for registrations table
2. sql/anomaly_thresholds_db.sql - generates anomaly_thresholds table for countries based on registrations table

   ```bash
   cd source
   python init_database.py
   ```

The service uses SQLite with the following table structure:

```sql
-- anomaly_thresholds table
CREATE TABLE anomaly_thresholds (
    country TEXT,
    registration_dt DATE,
    lower_bound REAL,
    upper_bound REAL,
    registrations_cnt INTEGER
);
```

## Installation & Setup

### Option 1: Docker (Recommended)

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd anomaly_detection
   ```

2. **Build and run the container**
   ```bash
   docker build -t anomaly-detection-api .
   docker run -p 8000:8000 anomaly-detection-api
   ```

### Option 2: Local Development

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set environment variables** (optional)
   ```bash
   export DATABASE_PATH=./source/anomaly_detection.db
   ```

3. **Initialize the database**
   ```bash
   cd source
   python init_database.py
   ```

4. **Run the application**
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

## API Endpoints

### Using the Interactive Documentation
Visit `http://localhost:8000/docs` in your browser for a complete interactive API interface where you can test all endpoints.

### Health Check
- **GET** `/` - Basic health check
- **GET** `/health` - Detailed health status with database info

### Anomaly Detection
- **POST** `/check_anomaly` - Check for anomalies on a specific date

### Cache Management  
- **DELETE** `/cache/clear` - Clear the threshold cache

### Documentation
- **GET** `/docs` - Interactive API documentation (Swagger UI)
- **GET** `/redoc` - Alternative API documentation

## API Usage Examples

```bash
# Test health endpoint
curl http://localhost:8000/health

# Test anomaly detection - UK spike day (should show anomaly)
curl -X POST "http://localhost:8000/check_anomaly" \
     -H "Content-Type: application/json" \
     -d '{"registration_dt": "2025-01-22"}'

# Test normal day (should show no anomalies)
curl -X POST "http://localhost:8000/check_anomaly" \
     -H "Content-Type: application/json" \
     -d '{"registration_dt": "2025-01-15"}'
```

### Check Anomalies for a Date

**Request:**
```bash
curl -X POST "http://localhost:8000/check_anomaly" \
     -H "Content-Type: application/json" \
     -d '{"registration_dt": "2024-01-15"}'
```

**Response:**
```json
{
  "US": {
    "is_anomaly": false,
    "registrations_cnt": 1250
  },
  "UK": {
    "is_anomaly": true,
    "registrations_cnt": 2100
  },
  "DE": {
    "is_anomaly": false,
    "registrations_cnt": 890
  }
}
```

## Error Handling

The API provides clear error responses:

- **400 Bad Request**: Invalid date format
- **404 Not Found**: No threshold data available for date
- **500 Internal Server Error**: Database or system errors


