WITH routes AS (
    SELECT
        r.route_id,
        r.route_type,
        COALESCE(d.nb_direct_disruptions, 0)
            AS nb_disruptions
    FROM {{ ref('stg_routes') }} r
    LEFT JOIN {{ ref('mart_gtfs_disruptions_by_line') }} d
        ON r.route_id = d.route_id
)

SELECT
    route_type,

    CASE route_type
        WHEN 0 THEN 'Tramway'
        WHEN 1 THEN 'Métro'
        WHEN 2 THEN 'RER / Train'
        WHEN 3 THEN 'Bus'
        WHEN 4 THEN 'Ferry'
        WHEN 5 THEN 'Tramway à câble'
        WHEN 6 THEN 'Transport par câble'
        WHEN 7 THEN 'Funiculaire'
        ELSE 'Autre'
    END AS transport_mode,

    COUNT(*) AS nb_total_routes,

    COUNT(*) FILTER (
        WHERE nb_disruptions > 0
    ) AS nb_disrupted_routes,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE nb_disruptions > 0
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS disruption_percentage

FROM routes
GROUP BY route_type
ORDER BY disruption_percentage DESC
