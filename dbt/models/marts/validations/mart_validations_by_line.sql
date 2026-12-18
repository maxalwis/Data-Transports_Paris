WITH line_validations AS (
    SELECT
        code_stif_trns,
        code_stif_res,
        code_stif_ligne,
        libelle_ligne,
        SUM(total_validations) AS nb_validations
    FROM {{ ref('int_validations_daily_by_line') }}
    WHERE code_stif_trns IS NOT NULL
        AND code_stif_res IS NOT NULL
        AND code_stif_ligne IS NOT NULL
        AND UPPER(TRIM(code_stif_res))
            NOT IN ('', 'ND', 'NON DEFINI')
        AND UPPER(TRIM(code_stif_ligne))
            NOT IN ('', 'ND', 'NON DEFINI')
    GROUP BY
        code_stif_trns,
        code_stif_res,
        code_stif_ligne,
        libelle_ligne
)

SELECT DISTINCT ON (
    code_stif_trns,
    code_stif_res,
    code_stif_ligne
)
    code_stif_trns,
    code_stif_res,
    code_stif_ligne,
    libelle_ligne AS line_name,
    SUM(nb_validations) OVER (
        PARTITION BY
            code_stif_trns,
            code_stif_res,
            code_stif_ligne
    ) AS total_validations
FROM line_validations
ORDER BY
    code_stif_trns,
    code_stif_res,
    code_stif_ligne,
    nb_validations DESC NULLS LAST,
    libelle_ligne
