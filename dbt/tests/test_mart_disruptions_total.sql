WITH expected AS (
    SELECT COUNT(*) AS total
    FROM {{ ref('int_disruptions_unique') }}
),

actual AS (
    SELECT
        'cause' AS indicator,
        COALESCE(SUM(nb_disruptions), 0) AS total
    FROM {{ ref('mart_disruptions_by_cause') }}

    UNION ALL

    SELECT
        'severity',
        COALESCE(SUM(nb_disruptions), 0)
    FROM {{ ref('mart_disruptions_by_severity') }}

    UNION ALL

    SELECT
        'date',
        COALESCE(SUM(nb_disruptions), 0)
    FROM {{ ref('mart_disruptions_by_date') }}
)

SELECT
    actual.indicator,
    expected.total AS expected_total,
    actual.total AS actual_total
FROM expected
CROSS JOIN actual
WHERE expected.total <> actual.total
