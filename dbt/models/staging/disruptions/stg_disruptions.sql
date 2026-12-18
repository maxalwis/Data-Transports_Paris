SELECT
    id,
    snapshot_id,
    prim_id,
    title,
    message,
    cause,
    severity,
    short_message,
    last_update
FROM {{ source('disruptions', 'disruptions') }}
