WITH latest_snapshot AS (
    SELECT
        id AS snapshot_id,
        collected_at,
        collected_at AT TIME ZONE 'Europe/Paris'
            AS observed_at_local
    FROM {{ ref('stg_disruption_snapshots') }}
    WHERE collected_at IS NOT NULL
    ORDER BY collected_at DESC, id DESC
    LIMIT 1
),

active_routes AS (
    SELECT DISTINCT
        r.route_id,
        r.route_type
    FROM {{ ref('int_disruption_impacted_objects') }} d

    JOIN latest_snapshot s
        ON d.snapshot_id = s.snapshot_id

    JOIN {{ ref('stg_routes') }} r
        ON d.impacted_object_prim_id = 'line:' || r.route_id

    WHERE d.impacted_object_type = 'line'

        AND EXISTS (
            SELECT 1
            FROM {{ ref('stg_disruption_periods') }} p
            WHERE p.disruption_id = d.disruption_id
                AND p.period_begin <= s.observed_at_local
                AND p.period_end > s.observed_at_local
        )
),

counts AS (
    SELECT
        route_type,
        COUNT(*) AS nb_disrupted_routes
    FROM active_routes
    GROUP BY route_type
)

SELECT
    s.collected_at,
    s.observed_at_local,
    r.route_type,
    r.transport_mode,
    r.nb_total_routes,

    COALESCE(c.nb_disrupted_routes, 0)
        AS nb_disrupted_routes,

    ROUND(
        100.0 * COALESCE(c.nb_disrupted_routes, 0)
        / NULLIF(r.nb_total_routes, 0),
        2
    ) AS disruption_percentage

FROM {{ ref('mart_disrupted_routes_by_type') }} r
CROSS JOIN latest_snapshot s

LEFT JOIN counts c
    ON r.route_type = c.route_type

ORDER BY disruption_percentage DESC
