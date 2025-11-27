# 📊 ComptaView

Application Streamlit pour la visualisation et l'analyse d'écritures comptables stockées sur une base de données PostgreSQL (Neon).

## 🚀 Fonctionnalités

*   **Explorateur** : Visualisation brute des données avec filtres (Journal, Année).
*   **Générateur de TCD** : Création de tableaux croisés dynamiques à la volée (Pivot Tables).
*   **Tableau de Bord** : KPIs et graphiques interactifs (Plotly).
*   **Performance** : Mise en cache des données (1h) et de la connexion pour optimiser les requêtes vers Neon.

## 🛠 Stack Technique

*   **Langage** : Python 3.9+
*   **Interface** : Streamlit
*   **Base de données** : PostgreSQL (Neon.tech)
*   **ORM/Driver** : SQLAlchemy, Psycopg2

## ⚙️ Installation

1.  **Cloner le projet** :
    ```bash
    git clone <votre-repo>
    cd "Comptabilite Front"
    ```

2.  **Créer et activer l'environnement virtuel** :
    ```bash
    # Windows
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    ```

3.  **Installer les dépendances** :
    ```bash
    pip install -r requirements.txt
    ```

## 🔐 Configuration

Créez un fichier `.streamlit/secrets.toml` à la racine du projet avec vos identifiants Neon :

```toml
[postgres]
url = "postgresql://user:password@host-name.neon.tech/dbname?sslmode=require"
```

> **Note** : Assurez-vous d'adapter les constantes (noms de tables/colonnes) dans `app.py` si votre schéma de base de données change.

## ▶️ Lancement

```bash
streamlit run app.py
```
