SELECT DISTINCT ON (
    disruption_prim_id,
    impacted_object_prim_id
)
    disruption_prim_id,
    impacted_object_prim_id AS line_prim_id,
    impacted_object_name AS line_name,
    mode,
    network_id,
    cause,
    severity,
    title,
    collected_at AS last_seen_at
FROM {{ ref('int_disruption_impacted_objects') }}
WHERE impacted_object_type = 'line'
    AND disruption_prim_id IS NOT NULL
    AND impacted_object_prim_id IS NOT NULL
ORDER BY
    disruption_prim_id,
    impacted_object_prim_id,
    collected_at DESC,
    snapshot_id DESC,
    disruption_id DESC,
    impacted_object_id DESC
	