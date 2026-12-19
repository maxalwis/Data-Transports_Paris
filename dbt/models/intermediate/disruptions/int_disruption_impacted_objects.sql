SELECT
    d.id AS disruption_id,
    d.prim_id AS disruption_prim_id,
    d.snapshot_id,
    d.cause,
    d.severity,
    d.title,
    o.id AS impacted_object_id,
    o.prim_id AS impacted_object_prim_id,
    o.name AS impacted_object_name,
    o.type AS impacted_object_type,
    o.mode,
    o.network_id,
    s.collected_at
FROM {{ ref('int_disruptions_operational') }} AS d

INNER JOIN {{ ref('stg_disruption_impacted_objects') }} AS dio
    ON d.id = dio.disruption_id

INNER JOIN {{ ref('stg_impacted_objects') }} AS o
    ON dio.impacted_object_id = o.id
    AND d.snapshot_id = o.snapshot_id

INNER JOIN {{ ref('stg_disruption_snapshots') }} AS s
    ON d.snapshot_id = s.id
