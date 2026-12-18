SELECT
    route_type,
    CASE route_type
        WHEN 0 THEN 'Tramway'
        WHEN 1 THEN 'Métro'
        WHEN 2 THEN 'Train'
        WHEN 3 THEN 'Bus'
        WHEN 4 THEN 'Ferry'
        WHEN 5 THEN 'Tramway à traction par câble'
        WHEN 6 THEN 'Transport par câble'
        WHEN 7 THEN 'Funiculaire'
        ELSE 'Autre'
    END AS transport_type,
    COUNT(*) AS nb_routes
FROM {{ ref('stg_routes') }}
GROUP BY route_type
