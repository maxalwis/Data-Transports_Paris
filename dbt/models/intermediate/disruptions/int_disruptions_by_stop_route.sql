WITH impacted_stops AS (
    SELECT DISTINCT
        d.disruption_prim_id,
        s.stop_id,
        s.location_type
    FROM {{ ref('int_disruption_impacted_objects') }} AS d

    INNER JOIN {{ ref('stg_stops') }} AS s
        ON d.impacted_object_prim_id = 'stop_point:' || s.stop_id

    WHERE d.impacted_object_type = 'stop_point'
        AND d.disruption_prim_id IS NOT NULL
)

SELECT
    impacted.disruption_prim_id,
    routes.route_id
FROM impacted_stops AS impacted

INNER JOIN {{ ref('int_gtfs_route_stops') }} AS routes
    ON impacted.stop_id = routes.stop_id

UNION

SELECT
    impacted.disruption_prim_id,
    routes.route_id
FROM impacted_stops AS impacted

INNER JOIN {{ ref('stg_stops') }} AS child
    ON child.parent_station = impacted.stop_id

INNER JOIN {{ ref('int_gtfs_route_stops') }} AS routes
    ON child.stop_id = routes.stop_id

WHERE impacted.location_type = 1
