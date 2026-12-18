SELECT
    (first_seen_at AT TIME ZONE 'Europe/Paris')::DATE
        AS observation_date,
    COUNT(*) AS nb_disruptions
FROM {{ ref('int_disruptions_unique') }}
GROUP BY 1
