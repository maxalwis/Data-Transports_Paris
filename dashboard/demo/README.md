# Instantané de démonstration

Le fichier `snapshot.json` est généré localement à partir des résultats analytiques
utilisés par le dashboard. Il n'est pas un dump de PostgreSQL, et ne contient
ni fichiers bruts, ni messages PRIM, ni identifiants de connexion.

## Attribution des données

Source : **Île-de-France Mobilités**, données agrégées et transformées par ce projet.
La date d'export est disponible dans `exported_at`. Les périodes de collecte sont
également affichées dans le dashboard.

- [GTFS — horaires prévus sur les lignes](https://prim.iledefrance-mobilites.fr/fr/jeux-de-donnees/offre-horaires-tc-gtfs-idfm),
  Licence Mobilités.
- [PRIM — Messages Info Trafic, requête globale](https://prim.iledefrance-mobilites.fr/fr/apis/idfm-disruptions_bulk),
  Licence Mobilités et conditions générales d'utilisation de l'API.
- [Validations du réseau de surface](https://data.iledefrance-mobilites.fr/explore/dataset/validations-reseau-surface-nombre-validations-par-jour-2eme-trimestre/),
  licence indiquée sur la fiche du jeu de données.
- [Validations du réseau ferré](https://data.iledefrance-mobilites.fr/explore/dataset/validations-reseau-ferre-nombre-validations-par-jour-2eme-trimestre/),
  Licence Ouverte v2.0 (Etalab selon la fiche).

Les données ne sont pas soumises à la licence MIT du code. Consulter
[les licences PRIM](https://prim.iledefrance-mobilites.fr/fr/licences) et les
licences des jeux effectivement exportés avant toute redistribution.
Le fichier n'est à publier qu'après vérification de ces conditions et de son contenu.
