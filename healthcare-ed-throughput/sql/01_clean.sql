-- 01_clean.sql
-- Turns the raw CMS text tables into typed, analysis-ready views.
-- Raw tables (all TEXT columns) are loaded by run_analysis.py:
--   raw_hospitals      <- data/hospital_general_information.csv
--   raw_ed_measures    <- data/ed_timeliness_measures.csv
-- CMS uses text such as 'Not Available' and 'N/A' for suppressed values.
-- Those become NULL so they are excluded from averages, not counted as zero.

DROP VIEW IF EXISTS hospitals;
CREATE VIEW hospitals AS
SELECT
    "Facility ID"        AS facility_id,
    "Facility Name"      AS facility_name,
    "State"              AS state,
    "Hospital Type"      AS hospital_type,
    "Hospital Ownership" AS ownership,
    "Emergency Services" AS has_emergency_services,
    CASE WHEN "Hospital overall rating" GLOB '[1-5]'
         THEN CAST("Hospital overall rating" AS INTEGER) END AS star_rating
FROM raw_hospitals;

-- One row per hospital with each emergency department measure as a column.
DROP VIEW IF EXISTS ed_hospital;
CREATE VIEW ed_hospital AS
WITH typed AS (
    SELECT
        "Facility ID" AS facility_id,
        "Measure ID"  AS measure_id,
        "Score"       AS score_text,
        CASE WHEN "Score" GLOB '[0-9]*' THEN CAST("Score" AS REAL) END AS score
    FROM raw_ed_measures
)
SELECT
    facility_id,
    MAX(CASE WHEN measure_id = 'EDV' AND score_text <> 'Not Available'
             THEN score_text END)                         AS ed_volume,
    MAX(CASE WHEN measure_id = 'OP_18b' THEN score END)   AS median_ed_minutes,
    MAX(CASE WHEN measure_id = 'OP_18c' THEN score END)   AS psych_ed_minutes,
    MAX(CASE WHEN measure_id = 'OP_18d' THEN score END)   AS transfer_ed_minutes,
    MAX(CASE WHEN measure_id = 'OP_22'  THEN score END)   AS left_without_seen_pct
FROM typed
GROUP BY facility_id;
