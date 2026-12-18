SELECT
    routes.route_id,
    routes.route_short_name,
    routes.route_long_name,
    routes.route_type,
    COUNT(route_stops.stop_id) AS nb_stops
FROM {{ ref('stg_routes') }} AS routes

LEFT JOIN {{ ref('int_gtfs_route_stops') }} AS route_stops
    ON routes.route_id = route_stops.route_id

GROUP BY
    routes.route_id,
    routes.route_short_name,
    routes.route_long_name,
    routes.route_type
