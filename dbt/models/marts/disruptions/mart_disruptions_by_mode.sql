WITH disruptions AS (
    SELECT
        disruption_prim_id,
        CASE mode
            WHEN 'Bus' THEN 'Bus'
            WHEN 'Metro' THEN 'Métro'
            WHEN 'Tramway' THEN 'Tramway'
            WHEN 'RapidTransit' THEN 'RER'
            WHEN 'LocalTrain' THEN 'Train'
            ELSE mode
        END AS transport_mode
    FROM {{ ref('int_disruption_impacted_objects') }}
    WHERE mode IS NOT NULL
        AND TRIM(mode) <> ''
)

SELECT
    transport_mode,
    COUNT(DISTINCT disruption_prim_id) AS nb_disruptions
FROM disruptions
GROUP BY transport_mode
ORDER BY nb_disruptions DESC
