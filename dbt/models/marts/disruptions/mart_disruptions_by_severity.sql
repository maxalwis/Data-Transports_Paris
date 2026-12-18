SELECT
    COALESCE(
        NULLIF(TRIM(severity), ''),
        'Non définie'
    ) AS disruption_severity,
    COUNT(*) AS nb_disruptions
FROM {{ ref('int_disruptions_unique') }}
GROUP BY 1
