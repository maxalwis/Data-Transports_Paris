# Transport Paris Data

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://transports-paris-data.streamlit.app/)

Projet de Data Engineering consacré aux transports en Île-de-France. Il automatise la collecte, la transformation, le stockage et l'analyse de données publiques d'Île-de-France Mobilités, du téléchargement des données sources jusqu'à leur visualisation dans un dashboard interactif.

**3 pipelines ETL · 35 modèles dbt · 114 tests automatisés · 82,2 % de couverture du code ETL**

Sur un chargement de référence effectué pendant le développement, la table GTFS `stop_times` contenait plus de 14 millions de lignes. La volumétrie dépend des données publiées par les sources.

## Démonstration en ligne

https://transports-paris-data.streamlit.app/

La démonstration utilise un instantané des données analytiques générées par le pipeline ETL. Elle est accessible sans installation locale, connexion PostgreSQL ni clé API PRIM. Les données ne sont pas actualisées en temps réel.

## Objectifs

- Construire une chaîne de traitement de données reproductible et automatisée.
- Analyser l'offre de transport théorique, la fréquentation et les perturbations du réseau.
- Historiser les observations PRIM pour suivre l'évolution des perturbations.
- Contrôler la qualité des données et suivre les performances des pipelines.

## Architecture

```mermaid
flowchart TD
    G["GTFS — horaires théoriques"] --> RAW["Fichiers sources (data/raw)"]
    V["Open Data — validations"] --> RAW
    R["API PRIM — perturbations"] --> RAW
    RAW --> ETL["ETL Python · pandas · NumPy"]
    A["Apache Airflow — 3 DAGs"] -. Orchestration .-> ETL
    ETL --> DB["PostgreSQL — public"]
    DB --> D["dbt — staging / intermediate / marts"]
    A -. Orchestration .-> D
    D --> ANA["PostgreSQL — analytics"]
    ETL --> MON["PostgreSQL — monitoring"]
    D --> MON
    ANA --> UI["Streamlit · Plotly"]
    MON --> UI
```

| Couche | Technologies | Rôle |
| --- | --- | --- |
| Ingestion et ETL | Python 3.12, requests, pandas, NumPy | Extraction, transformation et contrôles des données |
| Stockage | PostgreSQL 16, psycopg | Chargement transactionnel, intégrité référentielle et historisation |
| Orchestration | Apache Airflow 3.4.1, LocalExecutor | Planification, dépendances entre tâches et relances |
| Modélisation | dbt Core, dbt-postgres | Modèles SQL, agrégations et tests de données |
| Visualisation | Streamlit, Plotly | Dashboard et monitoring |
| Infrastructure et CI | Docker Compose, Make, pytest, GitHub Actions | Installation locale, automatisation et tests |

## Sources de données

Les données proviennent d'[Île-de-France Mobilités (Open Data)](https://data.iledefrance-mobilites.fr/) et du [portail PRIM](https://prim.iledefrance-mobilites.fr/).

| Source | Données exploitées | Accès |
| --- | --- | --- |
| [GTFS IDFM](https://eu.ftp.opendatasoft.com/stif/GTFS/IDFM-gtfs.zip) | Lignes, arrêts, trajets et horaires théoriques | Téléchargement public |
| Validations — réseau de surface | Nombre de validations journalières par ligne et catégorie de titre, deuxième trimestre | Open Data, CSV |
| Validations — réseau ferré | Nombre de validations journalières par arrêt et catégorie de titre, deuxième trimestre | Open Data, CSV |
| PRIM — Disruptions Bulk v2 | Signalements, périodes d'application et objets impactés | API, clé personnelle requise |

Les jeux de données de fréquentation utilisés sont identifiés dans [le module de téléchargement](ingestion/download_validations.py). Ils sont historiques : le dashboard affiche la période effectivement disponible dans les fichiers téléchargés.

Les fichiers bruts volumineux et les identifiants personnels ne sont pas versionnés. Ils sont respectivement téléchargés et configurés lors de l'installation.

## Orchestration des pipelines

| DAG | Fréquence (cron Airflow) | Traitement |
| --- | --- | --- |
| `gtfs_etl_pipeline` | `0 3 * * *` — quotidien | Téléchargement GTFS, vérification des clés, optimisation mémoire, chargement des quatre tables et dbt |
| `validations_etl_pipeline` | `0 5 * * 1` — hebdomadaire | Téléchargement surface et ferré, nettoyage, chargement et dbt |
| `disruptions_etl_pipeline` | `*/15 * * * *` — toutes les 15 minutes | Collecte PRIM, normalisation du JSON, historisation et dbt |

Les heures exactes suivent le fuseau horaire configuré dans Airflow. Une seule exécution simultanée est autorisée par DAG. Le pool `transport_db` dispose d'un slot afin de limiter les écritures concurrentes et la consommation de mémoire des tâches ETL et dbt.

Les données GTFS et de fréquentation sont remplacées transactionnellement après vérification. Les observations PRIM, elles, sont historisées dans `disruption_snapshots` et leurs tables associées ; une version déjà enregistrée n'est pas ajoutée une deuxième fois.

## Modélisation analytique

Le schéma PostgreSQL `analytics` comporte **35 modèles dbt** répartis en trois couches :

| Couche | Modèles | Rôle |
| --- | ---: | --- |
| Staging | 11 | Exposition et préparation des différentes sources |
| Intermediate | 7 | Jointures, déduplication et agrégations intermédiaires |
| Marts | 17 | Indicateurs destinés au dashboard |

Les modèles sont matérialisés en 17 vues et 18 tables : les marts et le modèle intermédiaire `int_gtfs_route_stops` sont des tables, les autres modèles intermédiaires et de staging sont des vues.

Le bootstrap exécute un `dbt build` complet à partir des tables sources initialisées, même lorsqu'elles sont vides. Les DAGs actualisent ensuite uniquement leurs modèles et leurs dépendants. Les tests dbt contrôlent notamment l'unicité, les valeurs nulles, les relations et la cohérence des agrégats.

## Dashboard

Le dashboard Streamlit est organisé en quatre pages :

| Page | Indicateurs |
| --- | --- |
| Vue d'ensemble | Répartition du réseau par mode, fréquentation et indicateurs clés |
| Fréquentation | Évolution journalière, moyenne par jour de semaine, catégories de titre, lignes et stations |
| Perturbations | Lignes impactées, répartition par mode, causes et sévérité ; historique et situation au dernier relevé |
| Qualité des données | Statuts ETL/dbt, durées, volumes traités ou vérifiés et contrôles de qualité |

Les indicateurs distinguent les perturbations directement rattachées à une ligne des rapprochements potentiels fondés sur les arrêts impactés.

## Qualité des données et fiabilité

- Validation des téléchargements (intégrité ZIP, présence des fichiers GTFS requis, colonnes attendues des CSV) et remplacement sécurisé des fichiers bruts.
- Optimisation des types numériques et catégoriels de `stop_times`, pour réduire sa consommation mémoire.
- Vérification des clés primaires et étrangères GTFS avant chargement.
- Chargements en masse par `COPY` PostgreSQL, avec reconstruction des contraintes de `stop_times` dans une transaction.
- Comparaison du nombre de lignes chargées et transformées pour GTFS et les validations ; annulation de la transaction en cas d'échec.
- Normalisation des perturbations, périodes, objets impactés et relations PRIM ; conservation des snapshots uniques.
- Suivi des exécutions dans `monitoring.pipeline_runs` : statuts, durées, erreurs, métriques JSONB et résultats des tests dbt.

## Installation locale

### Prérequis

- Linux ou Windows avec WSL2.
- Docker et Docker Compose v2.
- GNU Make et Python 3 (Python 3.12 pour l'environnement de tests).
- Connexion Internet et suffisamment d'espace disque et de mémoire pour le premier chargement GTFS.

### Démarrer l'infrastructure

Cloner ce dépôt et se placer à sa racine. En tant qu'utilisateur normal (sans `sudo` pour la génération du fichier de configuration), exécuter :

```bash
make setup
make build
make start
```

`make setup` crée le fichier `.env` depuis `.env.example`, génère des secrets PostgreSQL et JWT uniques et renseigne automatiquement l'UID Airflow. Un fichier `.env` existant n'est jamais écrasé.

Vérifier l'initialisation :

```bash
docker compose ps -a
docker compose logs --tail=30 airflow-init
```

Le service ponctuel `airflow-init` doit terminer avec le statut `Exited (0)`. Il initialise la base de métadonnées Airflow, le pool `transport_db` et le graphe complet dbt. Cette construction peut prendre plusieurs minutes lorsqu'un volume contient déjà des données.

| Service | Accès local |
| --- | --- |
| Dashboard | [http://localhost:8501](http://localhost:8501) |
| Airflow | [http://localhost:8080](http://localhost:8080) |
| PostgreSQL | `localhost:5433` (configurable via `DB_PORT`) |

Le compte Airflow est `admin`. Le mot de passe est généré automatiquement et conservé localement dans `orchestration/airflow_passwords.json`.

```bash
cat orchestration/airflow_passwords.json
```

Ne pas versionner ce fichier ni le fichier `.env`. Cette configuration est prévue pour un usage local de développement, pas pour un déploiement public de production.

### Alimenter le dashboard

Sur une installation vierge, les modèles analytiques existent mais ne contiennent pas encore de données métier. Les DAGs peuvent être initialement en pause.

1. Ouvrir Airflow et activer `gtfs_etl_pipeline`.
2. Attendre la fin de son exécution planifiée ou déclencher une exécution manuelle si aucune n'est en attente ou en cours.
3. Procéder de la même façon avec `validations_etl_pipeline`.
4. Ouvrir le dashboard après la réussite des tâches ETL et dbt.

Pour déclencher un DAG manuellement depuis le terminal :

```bash
docker compose exec airflow-api-server airflow dags trigger gtfs_etl_pipeline
```

Le premier traitement GTFS peut être long. Il est recommandé de lancer les pipelines volumineux l'un après l'autre, et de ne pas créer de nouvelles exécutions lorsqu'une précédente est déjà en cours.

### Activer les perturbations PRIM (facultatif)

1. Créer un compte et obtenir une clé API sur le [portail PRIM](https://prim.iledefrance-mobilites.fr/).
2. Renseigner la variable `PRIM_API_KEY` dans le fichier `.env`.
3. Exécuter `make start` pour prendre en compte la configuration.
4. Activer le DAG `disruptions_etl_pipeline` dans Airflow.

Une clé PRIM n'est pas nécessaire pour démarrer l'infrastructure ni pour exécuter les pipelines GTFS et de fréquentation. Sans clé, laisser le DAG PRIM en pause : le dashboard reste utilisable, mais les indicateurs de perturbations ne disposent pas de données collectées.

### Commandes utiles

| Commande | Description |
| --- | --- |
| `make ps` | Afficher l'état des services |
| `make logs` | Suivre les logs Docker Compose |
| `make db` | Ouvrir une session PostgreSQL dans le conteneur |
| `make start` | Démarrer les services en arrière-plan |
| `make down` | Arrêter et retirer les conteneurs en conservant les volumes |

**Attention :** ne pas utiliser `docker compose down -v` dans un environnement dont les données doivent être conservées. Comme les noms de conteneurs et certains ports sont fixes, arrêter le projet précédent avant de démarrer un autre clone sur la même machine ; conserver des noms de projets Compose distincts pour isoler les volumes.

## Démonstration publique sur Streamlit Cloud

Le mode démo réutilise le dashboard existant avec un instantané de ses résultats
analytiques. PostgreSQL, Airflow et une clé PRIM ne sont pas nécessaires sur
l'hébergement. La date d'export est visible sur chaque page ; les données et les
statuts présentés ne sont pas actualisés en direct.

Avec le projet local alimenté et PostgreSQL en fonctionnement, depuis le dépôt
principal et dans le venv Python :

```bash
make export-demo
python -m streamlit run streamlit_app.py --server.port 8502
```

L'export en lecture seule génère `dashboard/demo/snapshot.json` à partir des
requêtes SQL du dashboard. Vérifier son contenu et les
[conditions de réutilisation des sources](dashboard/demo/README.md) avant de le
versionner. Les métriques de monitoring publiées sont filtrées ; aucun message
d'erreur interne, secret ou fichier brut n'est exporté.

Pour déployer la démo, sélectionner le dépôt GitHub, la branche souhaitée et le
fichier **`streamlit_app.py`** sur Streamlit Community Cloud, avec Python 3.12.
L'instantané doit être inclus dans cette branche. Aucun secret de base de données
ou d'API n'est requis sur Streamlit Cloud. Regénérer puis commiter l'instantané
pour publier une nouvelle version des données. Le démarrage Docker classique
reste inchangé et utilise PostgreSQL.

## Tests et intégration continue

Les tests unitaires sont indépendants des services PostgreSQL, Airflow et des API externes.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make test
make coverage
```

Résultats de référence lors de la validation de ce projet :

- **106 tests unitaires réussis.**
- **82,20 % de couverture** sur `pipeline/` et `transformations/`, hors script manuel de diagnostic des perturbations.
- Seuil minimum de couverture : 75 %.

Le workflow [GitHub Actions](.github/workflows/ci.yml) installe les dépendances, vérifie leur cohérence et lance `make coverage` pour chaque push ou pull request. Les configurations [pytest](pytest.ini) et [coverage](.coveragerc) font partie du dépôt.

Les tests SQL dbt complètent les tests Python en vérifiant les données dans PostgreSQL. L'installation depuis un nouveau clone et les exécutions des trois DAGs ont également été vérifiées dans l'environnement Docker de développement.

## Structure du dépôt

```text
.
├── ingestion/          # Téléchargements et extraction
├── transformations/    # Nettoyage, validation, optimisation des données
├── database/           # Connexions et initialisation PostgreSQL
├── pipeline/           # ETL spécialisés et fonctions communes
├── orchestration/      # DAGs et initialisation Airflow
├── dbt/                # Modèles SQL et tests de données
├── dashboard/          # Application Streamlit et requêtes SQL
├── scripts/            # Génération de la configuration locale
├── tests/              # Tests unitaires
├── exploration/        # Scripts exploratoires
└── data/               # Données locales (non versionnées, hors .gitkeep)
```

## Périmètre et limites

- Le GTFS représente l'offre et les horaires théoriques ; il ne permet pas de mesurer à lui seul les retards ou la ponctualité réelle.
- La fréquentation correspond aux validations enregistrées, pas au nombre de voyageurs uniques. Elle est limitée à la période des jeux de données publics sélectionnés.
- L'historique PRIM débute lors de la première collecte. La situation actuelle correspond au dernier snapshot disponible, et non à un flux temps réel continu.
- La reproductibilité concerne le code, la configuration et les dépendances directes versionnées ; les sources publiques, les dépendances transitives et les images Docker peuvent évoluer.
- dbt Core utilise la version préliminaire `1.13.0b1`, conservée avec `dbt-postgres==1.11.0` pour reproduire l'environnement vérifié.

## Licence

Le code est distribué sous [licence MIT](LICENSE). Les données sources relèvent des conditions d'utilisation et des licences d'Île-de-France Mobilités.
