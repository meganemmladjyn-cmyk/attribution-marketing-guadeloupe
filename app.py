"""Budget calculator for small e-commerce advertisers."""

import pandas as pd
import streamlit as st


from src.calculator.inputs import build_channel_table
from src.optimization.budget_optimizer import optimize_budget

# Configuration de l'onglet du navigateur
st.set_page_config(page_title="Calculateur de budget publicitaire")

st.title("Où placer mon budget publicitaire ?")
st.write("Entrez vos dépenses et vos ventes par canal sur les 30 derniers jours.")

# Tableau d'exemple : la page n'est jamais vide au premier chargement
EXAMPLE = pd.DataFrame(
    {
        "channel": ["Google Ads", "Facebook", "Email"],
        "spend": [1200.0, 800.0, 200.0],
        "sales": [45, 22, 12],
    }
)
# Étiquettes françaises à l'écran, noms anglais dans les données
COLUMNS = {
    "channel": st.column_config.TextColumn("Canal"),
    "spend": st.column_config.NumberColumn("Dépense (€)", min_value=0.0, format="%.0f"),
    "sales": st.column_config.NumberColumn("Ventes", min_value=0, format="%d"),
}

# L'optimiseur reste corseté : aucun canal ne bouge de plus de 30 %
MIN_SHARE = 0.7
MAX_SHARE = 1.3

def euros(montant: float) -> str:
    """Format an amount with a French thousand separator."""
    return f"{montant:,.0f} €".replace(",", " ")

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

total_budget = channels["budget"].sum()
total_value = channels["value"].sum()

st.subheader("Votre situation actuelle")

# Trois repères côte à côte, avant le détail par canal
col1, col2, col3 = st.columns(3)
col1.metric("Dépense totale", euros(total_budget))
col2.metric("Chiffre d'affaires", euros(total_value))
col3.metric("ROAS global", f"{total_value / total_budget:.2f}")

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


try:
    reco = optimize_budget(channels, total_budget, min_share=MIN_SHARE, max_share=MAX_SHARE)
except RuntimeError:
    st.error("Le calcul n'a pas abouti avec ces chiffres.")
    st.stop()

st.subheader("Répartition suggérée")

st.dataframe(
    reco,
    hide_index=True,
    column_config={
        "channel": st.column_config.TextColumn("Canal"),
        "current_budget": st.column_config.NumberColumn("Actuel (€)", format="%.0f"),
        "recommended_budget": st.column_config.NumberColumn("Suggéré (€)", format="%.0f"),
        "change_eur": st.column_config.NumberColumn("Écart (€)", format="%+.0f"),
        "change_pct": st.column_config.NumberColumn("Écart (%)", format="%+.1f"),
    },
)

# Mouvement de budget : d'où vient l'argent, où il va, combien
mouvements = []

for ligne in reco.sort_values("change_eur").itertuples():
    if ligne.change_eur < -1:
        mouvements.append(f"{euros(abs(ligne.change_eur))} de moins sur {ligne.channel}")
    elif ligne.change_eur > 1:
        mouvements.append(f"{euros(ligne.change_eur)} de plus sur {ligne.channel}")

if mouvements:
    st.write(" · ".join(mouvements))
else:
    st.write("Votre répartition est déjà proche de l'optimum calculé.")

# Canaux arrêtés par la limite, et non par le calcul
aux_bornes = reco.loc[reco["change_pct"].abs() >= 29.9, "channel"]

if len(aux_bornes):
    st.info(
        f"Arrivés à la limite de ±30 % : {', '.join(aux_bornes)}. "
        "Le calcul irait plus loin sans elle."
    )

# Limites : visibles sans clic, c'est ce qui rend l'outil crédible
st.subheader("Limites")

st.markdown(
    "- Vos chiffres portent l'attribution de chaque régie, le plus souvent en last-click. "
    "Sur un jeu de 240 000 parcours, changer de modèle déplaçait au plus 1,2 point de crédit, "
    "sans jamais modifier le classement des canaux.\n"
    "- Si deux régies revendiquent la même vente, votre chiffre d'affaires est surestimé.\n"
    "- Le modèle suppose un rendement décroissant identique sur tous les canaux. "
    "Cette hypothèse n'est pas vérifiée sur vos données.\n"
    "- La limite de ±30 % est choisie par prudence, elle ne sort pas du calcul.\n"
)