SELECT
    stop_id,
    stop_name,
    stop_lon,
    stop_lat,
    location_type,
    parent_station,
    wheelchair_boarding
FROM {{ source('gtfs', 'stops') }}
