WITH source_total AS (
    SELECT SUM(nb_vald) AS total
    FROM {{ ref('stg_validations') }}
),

mart_total AS (
    SELECT SUM(total_validations) AS total
    FROM {{ ref('mart_validations_by_date') }}
)

SELECT
    source_total.total AS expected_total,
    mart_total.total AS actual_total
FROM source_total
CROSS JOIN mart_total
WHERE source_total.total IS DISTINCT FROM mart_total.total
