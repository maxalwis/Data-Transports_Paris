WITH daily_snapshots AS (
    SELECT
        (collected_at AT TIME ZONE 'Europe/Paris')::DATE
            AS observation_date,
        COUNT(*) AS nb_snapshots,
        MIN(collected_at) AS first_collected_at,
        MAX(collected_at) AS last_collected_at
    FROM {{ ref('stg_disruption_snapshots') }}
    GROUP BY 1
),

daily_disruptions AS (
    SELECT
        (d.collected_at AT TIME ZONE 'Europe/Paris')::DATE
            AS observation_date,
        r.route_type,
        COUNT(DISTINCT r.route_id) AS nb_disrupted_routes
    FROM {{ ref('int_disruption_impacted_objects') }} d
    JOIN {{ ref('stg_routes') }} r
        ON d.impacted_object_prim_id = 'line:' || r.route_id
    WHERE d.impacted_object_type = 'line'
    GROUP BY 1, 2
)

SELECT
    s.observation_date,
    r.route_type,
    r.transport_mode,
    r.nb_total_routes,

    COALESCE(d.nb_disrupted_routes, 0)
        AS nb_disrupted_routes,

    ROUND(
        100.0 * COALESCE(d.nb_disrupted_routes, 0)
        / NULLIF(r.nb_total_routes, 0),
        2
    ) AS disruption_percentage,

    s.nb_snapshots,
    s.first_collected_at,
    s.last_collected_at

FROM daily_snapshots s
CROSS JOIN {{ ref('mart_disrupted_routes_by_type') }} r

LEFT JOIN daily_disruptions d
    ON d.observation_date = s.observation_date
    AND d.route_type = r.route_type

ORDER BY s.observation_date, r.route_type
