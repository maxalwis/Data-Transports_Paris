SELECT
    id,
    jour,
    code_stif_trns,
    code_stif_res,
    code_stif_ligne,
    libelle_ligne,
    id_groupoflines,
    categorie_titre,
    nb_vald
FROM {{ source('validations', 'validations') }}
