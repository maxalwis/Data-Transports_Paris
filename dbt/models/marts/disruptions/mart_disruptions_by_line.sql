SELECT DISTINCT ON (line_prim_id)
    line_prim_id,
    line_name,
    mode,
    COUNT(*) OVER (
        PARTITION BY line_prim_id
    ) AS nb_disruptions
FROM {{ ref('int_disruptions_by_line') }}
WHERE TRIM(line_prim_id) <> ''
ORDER BY
    line_prim_id,
    last_seen_at DESC,
    disruption_prim_id
