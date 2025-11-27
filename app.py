import streamlit as st
import pandas as pd
import sqlalchemy
import plotly.express as px
import plotly.graph_objects as go

# --- Configuration ---
st.set_page_config(page_title="ComptaView", layout="wide")

# Constantes pour les noms de colonnes (ADAPTÉ AU SCHÉMA)
TABLE_NAME = "ecritures_comptables"
COL_DATE = "date_facture"
COL_JOURNAL = "nom_fichier"
COL_COMPTE = "compte"
COL_LIBELLE = "fournisseur"
COL_DEBIT = "montant"
COL_CREDIT = "credit_dummy" # Colonne virtuelle pour le crédit

# --- Connexion BDD ---
@st.cache_resource
def init_connection():
    """
    Initialise la connexion à la base de données PostgreSQL (Neon).
    Utilise st.secrets pour récupérer la chaîne de connexion.
    """
    try:
        # On suppose que le secret est stocké sous la forme d'une URL complète ou de composants
        # Option 1: URL complète dans st.secrets["postgres"]["url"]
        # Option 2: Composants dans st.secrets["connections"]["postgresql"] (format standard Streamlit)
        
        # Adaptation pour supporter les deux formats courants ou construire l'URL
        if "postgres" in st.secrets and "url" in st.secrets["postgres"]:
             db_url = st.secrets["postgres"]["url"]
        elif "connections" in st.secrets and "postgresql" in st.secrets["connections"]:
            # Construction manuelle si nécessaire, ou utilisation directe si supporté par sqlalchemy
            # Pour simplifier, on s'attend souvent à une URL complète pour Neon
            # Exemple de construction si on a les champs séparés:
            c = st.secrets["connections"]["postgresql"]
            db_url = f"postgresql://{c['username']}:{c['password']}@{c['host']}:{c['port']}/{c['database']}"
            if 'sslmode' in c:
                 db_url += f"?sslmode={c['sslmode']}"
            else:
                 # Neon nécessite souvent sslmode=require
                 db_url += "?sslmode=require"
        else:
            st.error("Secrets non configurés correctement. Vérifiez .streamlit/secrets.toml")
            return None

        engine = sqlalchemy.create_engine(db_url)
        return engine
    except Exception as e:
        st.error(f"Erreur de connexion à la base de données : {e}")
        return None

@st.cache_data(ttl=3600)
def load_data():
    """
    Charge les données depuis la base de données.
    Mise en cache pour 1 heure.
    """
    engine = init_connection()
    if engine is None:
        return pd.DataFrame()

    try:
        query = f"SELECT * FROM {TABLE_NAME}"
        df = pd.read_sql(query, engine)
        
        # Conversion des types si nécessaire
        if not df.empty:
            if COL_DATE in df.columns:
                df[COL_DATE] = pd.to_datetime(df[COL_DATE])
            
            # Création des colonnes manquantes (ex: Credit)
            if COL_DEBIT not in df.columns:
                df[COL_DEBIT] = 0.0
            if COL_CREDIT not in df.columns:
                df[COL_CREDIT] = 0.0
                
            # Assurer que les montants sont numériques
            df[COL_DEBIT] = pd.to_numeric(df[COL_DEBIT], errors='coerce').fillna(0)
            df[COL_CREDIT] = pd.to_numeric(df[COL_CREDIT], errors='coerce').fillna(0)
            
            # Gestion des valeurs nulles pour le journal/fichier
            if COL_JOURNAL in df.columns:
                 df[COL_JOURNAL] = df[COL_JOURNAL].fillna('Inconnu')
                
        return df
    except Exception as e:
        st.error(f"Erreur lors du chargement des données : {e}")
        return pd.DataFrame()

# --- Chargement des données ---
df = load_data()

# --- Interface ---
st.title("📊 ComptaView")

if df.empty:
    st.warning("Aucune donnée chargée. Vérifiez la connexion et le nom de la table.")
    st.stop()

# Navigation
page = st.sidebar.radio("Navigation", ["Explorateur", "Générateur de TCD", "Tableau de Bord"])

# --- Page Explorateur ---
if page == "Explorateur":
    st.header("Explorateur d'Écritures")
    
    # Filtres
    col1, col2 = st.columns(2)
    with col1:
        search_term = st.text_input("Recherche", placeholder="Rechercher dans toutes les colonnes...")
    with col2:
        annees = st.multiselect("Filtrer par Année", options=sorted(df[COL_DATE].dt.year.unique()))
    
    df_filtered = df.copy()
    
    # Filtre Recherche
    if search_term:
        mask = df_filtered.astype(str).apply(lambda x: x.str.contains(search_term, case=False, na=False)).any(axis=1)
        df_filtered = df_filtered[mask]

    # Filtre Année
    if annees:
        df_filtered = df_filtered[df_filtered[COL_DATE].dt.year.isin(annees)]
        
    # Tri personnalisé pour le compte (X/Y)
    def sort_key_compte(val):
        try:
            parts = str(val).split('/')
            if len(parts) == 2:
                return (int(parts[0]), int(parts[1]))
            return (0, 0) # Fallback
        except:
            return (0, 0)

    # On crée une colonne temporaire pour le tri
    df_filtered['_sort_key'] = df_filtered[COL_COMPTE].apply(sort_key_compte)
    df_filtered = df_filtered.sort_values('_sort_key').drop(columns=['_sort_key'])

    # Configuration de l'affichage
    column_config = {
        COL_DATE: st.column_config.DateColumn(
            "Date Facture",
            format="DD/MM/YYYY"
        ),
        COL_DEBIT: st.column_config.NumberColumn(
            "Montant",
            format="%.2f €",
            min_value=0,
        ),
        # Masquer les colonnes inutiles
        "id": None,
        COL_CREDIT: None,
    }

    st.dataframe(
        df_filtered, 
        use_container_width=True,
        hide_index=True,
        column_config=column_config
    )
    st.caption(f"{len(df_filtered)} écritures affichées.")

# --- Page Générateur de TCD ---
elif page == "Générateur de TCD":
    st.header("Générateur de Tableau Croisé Dynamique")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        index_col = st.selectbox("Lignes (Index)", options=[COL_JOURNAL, COL_COMPTE, COL_LIBELLE, COL_DATE])
    with col2:
        columns_col = st.selectbox("Colonnes", options=[None, "Mois", "Année", COL_JOURNAL])
    with col3:
        values_col = st.multiselect("Valeurs", options=[COL_DEBIT, COL_CREDIT], default=[COL_DEBIT, COL_CREDIT])
        agg_func = st.selectbox("Fonction d'agrégation", options=["sum", "mean", "count"], index=0)

    if index_col and values_col:
        # Préparation des données pour le pivot
        df_pivot_source = df.copy()
        
        # Gestion des colonnes temporelles virtuelles
        if columns_col == "Mois":
            df_pivot_source["Mois"] = df_pivot_source[COL_DATE].dt.to_period('M').astype(str)
            pivot_cols = "Mois"
        elif columns_col == "Année":
            df_pivot_source["Année"] = df_pivot_source[COL_DATE].dt.year
            pivot_cols = "Année"
        else:
            pivot_cols = columns_col

        try:
            pivot_table = pd.pivot_table(
                df_pivot_source,
                values=values_col,
                index=index_col,
                columns=pivot_cols,
                aggfunc=agg_func,
                fill_value=0
            )
            st.dataframe(pivot_table, use_container_width=True)
        except Exception as e:
            st.error(f"Erreur lors de la création du TCD : {e}")

# --- Page Tableau de Bord ---
elif page == "Tableau de Bord":
    st.header("Tableau de Bord Synthétique")
    
    # KPI
    total_debit = df[COL_DEBIT].sum()
    total_credit = df[COL_CREDIT].sum()
    
    kpi1, kpi2, kpi3 = st.columns(3)
    kpi1.metric("Total Débit", f"{total_debit:,.2f} €")
    kpi2.metric("Total Crédit", f"{total_credit:,.2f} €")
    kpi3.metric("Solde Global", f"{total_debit - total_credit:,.2f} €")
    
    st.divider()
    
    # Graphiques
    col_chart1, col_chart2 = st.columns(2)
    
    with col_chart1:
        st.subheader("Évolution par Mois")
        df_monthly = df.groupby(df[COL_DATE].dt.to_period('M').astype(str))[[COL_DEBIT, COL_CREDIT]].sum().reset_index()
        df_monthly.columns = ['Mois', 'Débit', 'Crédit']
        fig_bar = px.bar(df_monthly, x='Mois', y=['Débit', 'Crédit'], barmode='group', title="Débit/Crédit par Mois")
        st.plotly_chart(fig_bar, use_container_width=True)
        
    with col_chart2:
        st.subheader("Répartition par Journal")
        df_journal = df.groupby(COL_JOURNAL)[[COL_DEBIT]].sum().reset_index()
        fig_pie = px.pie(df_journal, values=COL_DEBIT, names=COL_JOURNAL, title="Répartition des Débits par Journal")
        st.plotly_chart(fig_pie, use_container_width=True)
