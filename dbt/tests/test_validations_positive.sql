SELECT
    id,
    nb_vald
FROM {{ ref('stg_validations') }}
WHERE nb_vald < 0
