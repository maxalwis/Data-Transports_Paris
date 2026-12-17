from pipeline.common.verify import verify_table


def verify_validations(conn, df):
    """Verifie le chargement des donnees de frequentation."""

    verify_table(conn, "validations", len(df))

    print("Verification frequentation terminee avec succes !")
