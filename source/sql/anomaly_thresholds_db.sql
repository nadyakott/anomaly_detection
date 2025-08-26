-- Create anomaly_thresholds table
CREATE TABLE IF NOT EXISTS anomaly_thresholds (
    registration_dt DATE,
    country TEXT,
    lower_bound FLOAT,
    upper_bound FLOAT,
    registrations_cnt INT
);

INSERT INTO anomaly_thresholds (registration_dt, country, lower_bound, upper_bound, registrations_cnt)
WITH sliding_stats AS (
    SELECT
        country,
        registration_dt,
        registrations_cnt,
        ROW_NUMBER() OVER (PARTITION BY country ORDER BY registration_dt) as row_num,
        AVG(registrations_cnt) OVER (
            PARTITION BY country
            ORDER BY registration_dt
            ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING
        ) AS avg_cnt,
        SQRT(
            COALESCE(
                AVG(registrations_cnt * registrations_cnt) OVER (
                    PARTITION BY country
                    ORDER BY registration_dt
                    ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING
                ) -
                (AVG(registrations_cnt) OVER (
                    PARTITION BY country
                    ORDER BY registration_dt
                    ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING
                )) * (AVG(registrations_cnt) OVER (
                    PARTITION BY country
                    ORDER BY registration_dt
                    ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING
                ))
            , 0)
        ) AS std_cnt
    FROM registrations
)
SELECT
    registration_dt,
    country,
    ROUND(avg_cnt - 3 * std_cnt, 2) AS lower_bound,
    ROUND(avg_cnt + 3 * std_cnt, 2) AS upper_bound,
    registrations_cnt
FROM sliding_stats
WHERE row_num > 7  -- Only include rows that have at least 7 preceding days
ORDER BY country, registration_dt;