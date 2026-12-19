SELECT
    id_zdc,
    MIN(libelle_arret) AS station_name,
    SUM(nb_vald) AS total_validations,
    MIN(jour) AS date_debut,
    MAX(jour) AS date_fin
FROM {{ ref('stg_validations_rail') }}
WHERE id_zdc IS NOT NULL
    AND TRIM(id_zdc) <> ''
GROUP BY id_zdc
ORDER BY total_validations DESC NULLS LAST
