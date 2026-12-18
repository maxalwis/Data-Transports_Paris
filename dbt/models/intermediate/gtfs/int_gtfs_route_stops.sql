{{ config(materialized='table') }}
SELECT DISTINCT
    trips.route_id,
    stop_times.stop_id
FROM {{ ref('stg_trips') }} AS trips
INNER JOIN {{ ref('stg_stop_times') }} AS stop_times
    ON trips.trip_id = stop_times.trip_id
