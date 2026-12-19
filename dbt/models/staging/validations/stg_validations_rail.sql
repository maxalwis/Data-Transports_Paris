SELECT
    id,
    jour,
    code_stif_trns,
    code_stif_res,
    code_stif_arret,
    id_zdc,
    libelle_arret,
    categorie_titre,
    nb_vald,
    nb_vald_raw
FROM {{ source('rail_validations_raw', 'validations_rail') }}
