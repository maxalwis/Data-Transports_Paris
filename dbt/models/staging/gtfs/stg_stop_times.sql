SELECT
    trip_id,
    stop_id,
    stop_sequence,
    arrival_time,
    departure_time,
    pickup_type,
    drop_off_type,
    timepoint
FROM {{ source('gtfs', 'stop_times') }}
