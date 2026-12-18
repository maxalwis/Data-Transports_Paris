SELECT
    routes.route_id,
    COUNT(mart.route_id) AS nb_occurrences
FROM {{ ref('stg_routes') }} AS routes

LEFT JOIN {{ ref('mart_gtfs_disruptions_by_line') }} AS mart
    ON routes.route_id = mart.route_id

GROUP BY routes.route_id
HAVING COUNT(mart.route_id) <> 1
