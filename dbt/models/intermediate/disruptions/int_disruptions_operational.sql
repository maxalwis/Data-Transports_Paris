SELECT *
FROM {{ ref('stg_disruptions') }}
WHERE severity IN ('BLOQUANTE', 'PERTURBEE')
