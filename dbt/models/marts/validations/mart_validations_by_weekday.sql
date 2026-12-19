WITH daily AS (
    SELECT
        EXTRACT(ISODOW FROM jour)::INT AS weekday,
        total_validations
    FROM {{ ref('mart_validations_by_date') }}
)

SELECT
    weekday,
    CASE weekday
        WHEN 1 THEN 'Lundi'
        WHEN 2 THEN 'Mardi'
        WHEN 3 THEN 'Mercredi'
        WHEN 4 THEN 'Jeudi'
        WHEN 5 THEN 'Vendredi'
        WHEN 6 THEN 'Samedi'
        WHEN 7 THEN 'Dimanche'
    END AS weekday_name,
    ROUND(AVG(total_validations)) AS avg_validations,
    COUNT(*) AS nb_days
FROM daily
GROUP BY weekday
ORDER BY weekday
