SELECT
    id,
    disruption_id,
    period_begin,
    period_end
FROM {{ source('disruptions', 'disruption_periods') }}
