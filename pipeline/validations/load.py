from pipeline.common.load import load_dataframe

def load_validations(conn, df):
    """Charge les donnees de frequentation dans PostgreSQL."""

    with conn.transaction():
        conn.execute(
            """
            TRUNCATE TABLE validations
            """
        )

        load_dataframe(
            conn,
            df,
            "validations",
            [
                "jour",
                "code_stif_trns",
                "code_stif_res",
                "code_stif_ligne",
                "libelle_ligne",
                "id_groupoflines",
                "categorie_titre",
                "nb_vald"
            ]
        )

    print("Chargement de la frequentation termine !")
