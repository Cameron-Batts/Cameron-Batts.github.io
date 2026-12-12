-- 02_analysis.sql
-- Each query starts with a "-- name:" line. run_analysis.py runs them in order
-- and saves each result to results/<name>.csv.
-- SQLite has no MEDIAN(), so medians use ROW_NUMBER() and COUNT() windows.

-- name: q01_coverage
-- How many hospitals report each emergency department measure?
SELECT
    COUNT(*)                                 AS hospitals_in_file,
    SUM(ed_volume IS NOT NULL)               AS report_ed_volume,
    SUM(median_ed_minutes IS NOT NULL)       AS report_median_ed_time,
    SUM(psych_ed_minutes IS NOT NULL)        AS report_psych_ed_time,
    SUM(left_without_seen_pct IS NOT NULL)   AS report_left_without_seen,
    (SELECT AVG(v) FROM (
        SELECT median_ed_minutes AS v,
               ROW_NUMBER() OVER (ORDER BY median_ed_minutes) AS rn,
               COUNT(*)     OVER ()                           AS n
        FROM ed_hospital WHERE median_ed_minutes IS NOT NULL)
     WHERE rn IN ((n + 1) / 2, (n + 2) / 2))  AS national_median_minutes
FROM ed_hospital;

-- name: q02_ed_time_by_volume
-- Median ED time (discharged patients) by ED volume category.
WITH base AS (
    SELECT ed_volume, median_ed_minutes AS v
    FROM ed_hospital
    WHERE ed_volume IS NOT NULL AND median_ed_minutes IS NOT NULL
),
ordered AS (
    SELECT ed_volume, v,
           ROW_NUMBER() OVER (PARTITION BY ed_volume ORDER BY v) AS rn,
           COUNT(*)     OVER (PARTITION BY ed_volume)            AS n
    FROM base
)
SELECT
    ed_volume,
    MAX(n)                                                    AS hospitals,
    ROUND(AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2) THEN v END), 1)
                                                              AS median_minutes
FROM ordered
GROUP BY ed_volume
ORDER BY CASE ed_volume WHEN 'low' THEN 1 WHEN 'medium' THEN 2
                        WHEN 'high' THEN 3 WHEN 'very high' THEN 4 END;

-- name: q03_left_without_seen_by_quartile
-- Do hospitals with longer ED times also lose more patients before they are seen?
WITH ranked AS (
    SELECT median_ed_minutes, left_without_seen_pct,
           NTILE(4) OVER (ORDER BY median_ed_minutes) AS time_quartile
    FROM ed_hospital
    WHERE median_ed_minutes IS NOT NULL AND left_without_seen_pct IS NOT NULL
)
SELECT
    time_quartile,
    COUNT(*)                              AS hospitals,
    MIN(median_ed_minutes)                AS min_minutes,
    MAX(median_ed_minutes)                AS max_minutes,
    ROUND(AVG(left_without_seen_pct), 2)  AS avg_left_without_seen_pct
FROM ranked
GROUP BY time_quartile
ORDER BY time_quartile;

-- name: q04_psych_gap
-- Mental health patients versus all discharged patients, same hospitals.
WITH paired AS (
    SELECT median_ed_minutes AS general, psych_ed_minutes AS psych,
           psych_ed_minutes - median_ed_minutes AS gap
    FROM ed_hospital
    WHERE median_ed_minutes IS NOT NULL AND psych_ed_minutes IS NOT NULL
),
ordered AS (
    SELECT general, psych, gap,
           ROW_NUMBER() OVER (ORDER BY general) AS rn_g,
           ROW_NUMBER() OVER (ORDER BY psych)   AS rn_p,
           ROW_NUMBER() OVER (ORDER BY gap)     AS rn_gap,
           COUNT(*)     OVER ()                 AS n
    FROM paired
)
SELECT
    MAX(n) AS hospitals,
    AVG(CASE WHEN rn_g   IN ((n + 1) / 2, (n + 2) / 2) THEN general END) AS median_general_minutes,
    AVG(CASE WHEN rn_p   IN ((n + 1) / 2, (n + 2) / 2) THEN psych   END) AS median_psych_minutes,
    AVG(CASE WHEN rn_gap IN ((n + 1) / 2, (n + 2) / 2) THEN gap     END) AS median_gap_minutes,
    ROUND(100.0 * SUM(psych >= 2 * general) / MAX(n), 1)                AS pct_psych_at_least_double
FROM ordered;

-- name: q05_state_ranking
-- States ranked by the median of their hospitals' ED times (states with 10+ reporting hospitals).
WITH base AS (
    SELECT h.state, e.median_ed_minutes AS v
    FROM ed_hospital e
    JOIN hospitals h USING (facility_id)
    WHERE e.median_ed_minutes IS NOT NULL
),
ordered AS (
    SELECT state, v,
           ROW_NUMBER() OVER (PARTITION BY state ORDER BY v) AS rn,
           COUNT(*)     OVER (PARTITION BY state)            AS n
    FROM base
),
state_medians AS (
    SELECT state, MAX(n) AS hospitals,
           AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2) THEN v END) AS median_minutes
    FROM ordered
    GROUP BY state
    HAVING MAX(n) >= 10
)
SELECT
    RANK() OVER (ORDER BY median_minutes DESC) AS rank_longest,
    state, hospitals, median_minutes
FROM state_medians
ORDER BY rank_longest;

-- name: q06_ed_time_by_star_rating
-- ED time by CMS overall star rating.
WITH base AS (
    SELECT h.star_rating, e.median_ed_minutes AS v
    FROM ed_hospital e
    JOIN hospitals h USING (facility_id)
    WHERE e.median_ed_minutes IS NOT NULL AND h.star_rating IS NOT NULL
),
ordered AS (
    SELECT star_rating, v,
           ROW_NUMBER() OVER (PARTITION BY star_rating ORDER BY v) AS rn,
           COUNT(*)     OVER (PARTITION BY star_rating)            AS n
    FROM base
)
SELECT
    star_rating,
    MAX(n) AS hospitals,
    AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2) THEN v END) AS median_minutes
FROM ordered
GROUP BY star_rating
ORDER BY star_rating;
