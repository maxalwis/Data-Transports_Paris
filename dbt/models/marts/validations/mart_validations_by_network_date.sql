WITH surface AS (
    SELECT
        jour,
        'Surface' AS network,
        total_validations
    FROM {{ ref('mart_validations_by_date') }}
),

rail AS (
    SELECT
        jour,
        'Ferre' AS network,
        SUM(nb_vald) AS total_validations
    FROM {{ ref('stg_validations_rail') }}
    GROUP BY jour
)

SELECT * FROM surface

UNION ALL

SELECT * FROM rail
