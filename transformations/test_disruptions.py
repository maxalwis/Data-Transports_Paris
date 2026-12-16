from ingestion.extract import extract_disruptions
from transformations.transform_disruptions import transform_disruptions


def main():
    """Teste la transformation des données PRIM."""

    data = extract_disruptions()

    if data is None:
        raise ValueError("Extraction PRIM impossible.")

    result = transform_disruptions(data)

    print("\n--- Résultats de la transformation ---")

    print("Perturbations :", result["disruptions"].shape)
    print("Périodes :", result["periods"].shape)
    print("Objets impactés :", result["impacted_objects"].shape)
    print("Relations :", result["relations"].shape)

    print("\nColonnes des perturbations :")
    print(result["disruptions"].columns.tolist())

    print("\nExemple de relation :")
    print(result["relations"].head())

    print("\nDernière mise à jour :", result["last_updated"])

    print("\n--- Contrôle des identifiants ---")

    print(
        "Perturbations uniques :",
        result["disruptions"]["prim_id"].nunique()
    )

    print(
        "Objets uniques :",
        result["impacted_objects"]["prim_id"].nunique()
    )

    print(
        "Relations sans doublons :",
        result["relations"].drop_duplicates().shape[0]
    )

    print(
        "Colonnes perturbations :",
        result["disruptions"].columns.tolist()
    )

    print(
        "Identifiants de perturbations absents :",
        len(
            set(result["relations"]["disruption_prim_id"])
            - set(result["disruptions"]["prim_id"])
        )
    )


if __name__ == "__main__":
    main()
