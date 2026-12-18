SELECT
    id,
    snapshot_id,
    prim_id,
    name,
    type,
    mode,
    network_id
FROM {{ source('disruptions', 'impacted_objects') }}
