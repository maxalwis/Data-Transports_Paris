SELECT
    jour,
    code_stif_trns,
    code_stif_res,
    code_stif_ligne,
    id_groupoflines,
    libelle_ligne,
    categorie_titre,
    SUM(nb_vald) AS total_validations
FROM {{ ref('stg_validations') }}
GROUP BY
    jour,
    code_stif_trns,
    code_stif_res,
    code_stif_ligne,
    id_groupoflines,
    libelle_ligne,
    categorie_titre
