SELECT DISTINCT ON (d.prim_id)
    d.prim_id,
    d.title,
    d.cause,
    d.severity,
    MIN(s.collected_at) OVER (
        PARTITION BY d.prim_id
    ) AS first_seen_at,
    s.collected_at AS last_seen_at
FROM {{ ref('int_disruptions_operational') }} AS d

INNER JOIN {{ ref('stg_disruption_snapshots') }} AS s
    ON d.snapshot_id = s.id

WHERE d.prim_id IS NOT NULL
    AND TRIM(d.prim_id) <> ''

ORDER BY
    d.prim_id,
    s.collected_at DESC,
    d.snapshot_id DESC,
    d.id DESC
