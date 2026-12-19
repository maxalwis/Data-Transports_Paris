WITH validations AS (
    SELECT
        COALESCE(
            NULLIF(TRIM(categorie_titre), ''),
            'NON DEFINI'
        ) AS ticket_category,
        total_validations
    FROM {{ ref('int_validations_daily_by_line') }}
)

SELECT
    ticket_category,
    SUM(total_validations) AS total_validations
FROM validations
GROUP BY ticket_category
ORDER BY total_validations DESC
