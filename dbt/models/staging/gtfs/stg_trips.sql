SELECT
    trip_id,
    route_id,
    service_id,
    trip_headsign,
    direction_id,
    shape_id,
    wheelchair_accessible,
    bikes_allowed
FROM {{ source('gtfs', 'trips') }}
