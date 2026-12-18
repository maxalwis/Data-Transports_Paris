WITH stop_disruptions AS (
    SELECT
        route_id,
        COUNT(*) AS nb_disruptions
    FROM {{ ref('int_disruptions_by_stop_route') }}
    GROUP BY route_id
)

SELECT
    routes.route_id,
    routes.route_short_name,
    routes.route_long_name,
    routes.route_type,
    COALESCE(d.nb_disruptions, 0) AS nb_direct_disruptions,
    COALESCE(s.nb_disruptions, 0) AS nb_potential_stop_disruptions
FROM {{ ref('stg_routes') }} AS routes

LEFT JOIN {{ ref('mart_disruptions_by_line') }} AS d
    ON d.line_prim_id = 'line:' || routes.route_id

LEFT JOIN stop_disruptions AS s
    ON routes.route_id = s.route_id
