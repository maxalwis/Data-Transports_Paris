SELECT
    disruption_id,
    impacted_object_id
FROM {{ source('disruptions', 'disruption_impacted_objects') }}
