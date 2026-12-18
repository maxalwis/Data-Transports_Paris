SELECT
    disruption_id,
    impacted_object_id,
    COUNT(*) AS nb_occurrences
FROM {{ ref('stg_disruption_impacted_objects') }}
GROUP BY
    disruption_id,
    impacted_object_id
HAVING COUNT(*) > 1
