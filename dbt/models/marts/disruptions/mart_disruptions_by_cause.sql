SELECT
    COALESCE(
        NULLIF(TRIM(cause), ''),
        'Non définie'
    ) AS disruption_cause,
    COUNT(*) AS nb_disruptions
FROM {{ ref('int_disruptions_unique') }}
GROUP BY 1
