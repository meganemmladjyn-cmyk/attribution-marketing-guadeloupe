"""Budget calculator for small e-commerce advertisers."""

import pandas as pd
import streamlit as st

from src.calculator.inputs import build_channel_table

# Configuration de l'onglet du navigateur
st.set_page_config(page_title="Calculateur de budget publicitaire")

st.title("Où placer mon budget publicitaire ?")
st.write("Entrez vos dépenses et vos ventes par canal sur les 30 derniers jours.")

# Tableau d'exemple : la page n'est jamais vide au premier chargement
EXAMPLE = pd.DataFrame(
    {
        "channel": ["Google Ads", "Facebook", "Email"],
        "spend": [1200.0, 800.0, 200.0],
        "sales": [45, 30, 12],
    }
)
# Étiquettes françaises à l'écran, noms anglais dans les données
COLUMNS = {
    "channel": st.column_config.TextColumn("Canal"),
    "spend": st.column_config.NumberColumn("Dépense (€)", min_value=0.0, format="%.0f"),
    "sales": st.column_config.NumberColumn("Ventes", min_value=0, format="%d"),
}

# Tableau éditable : l'utilisateur modifie, Streamlit renvoie le tableau à jour
rows = st.data_editor(EXAMPLE, num_rows="dynamic", column_config=COLUMNS)

# Panier moyen : convertit un nombre de ventes en chiffre d'affaires
average_basket = st.number_input(
    "Panier moyen (€)",
    min_value=0.0,
    value=68.0,
    step=1.0,
)

# Validation : on tente, et on affiche un message propre si ça coince
try:
    channels = build_channel_table(rows, average_basket)
except ValueError as error:
    st.warning(str(error))
    st.stop()

# ROAS : chiffre d'affaires rapporté à la dépense
channels["roas"] = channels["value"] / channels["budget"]

st.subheader("Votre situation actuelle")

st.dataframe(
    channels,
    hide_index=True,
    column_config={
        "channel": st.column_config.TextColumn("Canal"),
        "budget": st.column_config.NumberColumn("Dépense (€)", format="%.0f"),
        "value": st.column_config.NumberColumn("Chiffre d'affaires (€)", format="%.0f"),
        "roas": st.column_config.NumberColumn("ROAS", format="%.2f"),
    },
)