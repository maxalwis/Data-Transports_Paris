SELECT
    jour,
    SUM(total_validations) AS total_validations
FROM {{ ref('int_validations_daily_by_line') }}
GROUP BY jour
