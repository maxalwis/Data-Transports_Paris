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


def load_rail_validations(conn, df):
    """Charge les validations du reseau ferre dans une table distincte."""
    with conn.transaction():
        conn.execute("TRUNCATE TABLE public.validations_rail")
        load_dataframe(
            conn,
            df,
            "validations_rail",
            [
                "jour",
                "code_stif_trns",
                "code_stif_res",
                "code_stif_arret",
                "id_zdc",
                "libelle_arret",
                "categorie_titre",
                "nb_vald",
                "nb_vald_raw"
            ]
        )
    print("Chargement de la frequentation ferree termine !")
