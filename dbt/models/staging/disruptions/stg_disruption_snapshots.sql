SELECT
    id,
    collected_at,
    source_updated_at
FROM {{ source('disruptions', 'disruption_snapshots') }}
