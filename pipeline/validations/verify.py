from pipeline.common.verify import verify_table


def verify_validations(conn, df):
    """Verifie le chargement des donnees de frequentation."""

    verify_table(conn, "validations", len(df))

    print("Verification frequentation terminee avec succes !")


def verify_rail_validations(conn, df):
    """Verifie le chargement du reseau ferre."""
    verify_table(conn, "validations_rail", len(df))
    print("Verification de la frequentation ferree terminee !")
