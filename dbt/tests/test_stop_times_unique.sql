SELECT
    trip_id,
    stop_sequence,
    COUNT(*) AS nb_occurrences
FROM {{ ref('stg_stop_times') }}
GROUP BY trip_id, stop_sequence
HAVING COUNT(*) > 1
