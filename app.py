"""Budget calculator for small e-commerce advertisers."""

import pandas as pd
import streamlit as st

from src.calculator.inputs import build_channel_table
from src.calculator.stability import check_stability, overall_verdict
from src.optimization.budget_optimizer import optimize_budget

# Configuration de l'onglet du navigateur
st.set_page_config(page_title="Calculateur de budget publicitaire")

st.title("Où placer mon budget publicitaire ?")
st.write("Entrez vos dépenses et vos ventes par canal sur les 30 derniers jours.")
st.caption("Aucune donnée n'est enregistrée. Tout disparaît quand vous fermez la page.")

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
    "channel": st.column_config.TextColumn(
        "Canal",
        help="Le nom du levier : Google Ads, Facebook, Email, TikTok, affiliation.",
    ),
    "spend": st.column_config.NumberColumn(
        "Dépense (€)",
        min_value=0.0,
        format="%.0f",
        help="Ce que vous avez payé à la régie sur la période.",
    ),
    "sales": st.column_config.NumberColumn(
        "Ventes",
        min_value=0,
        format="%d",
        help="Les commandes que ce canal s'attribue dans son tableau de bord.",
    ),
}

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
    help="Le montant moyen d'une commande : chiffre d'affaires divisé par commandes.",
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
col3.metric(
    "ROAS global",
    f"{total_value / total_budget:.2f}",
    help="Return On Ad Spend : euros encaissés pour 1 € dépensé.",
)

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

st.subheader("Répartition suggérée")

# Curseur de prudence : quelle latitude laisser au calcul
amplitude = st.slider(
    "Mouvement maximal autorisé par canal (%)",
    min_value=10,
    max_value=90,
    value=30,
    step=5,
    help=(
        "De combien un budget peut bouger. À 30 %, 1 000 € peut descendre "
        "à 700 € ou monter à 1 300 €."
    ),
)

min_share = 1 - amplitude / 100
max_share = 1 + amplitude / 100

try:
    reco = optimize_budget(channels, total_budget, min_share=min_share, max_share=max_share)
except RuntimeError:
    st.error("Le calcul n'a pas abouti avec ces chiffres.")
    st.stop()

st.dataframe(
    reco[["channel", "current_budget", "recommended_budget", "change_eur"]],
    hide_index=True,
    column_config={
        "channel": st.column_config.TextColumn("Canal"),
        "current_budget": st.column_config.NumberColumn("Actuel (€)", format="%.0f"),
        "recommended_budget": st.column_config.NumberColumn("Suggéré (€)", format="%.0f"),
        "change_eur": st.column_config.NumberColumn("Écart (€)", format="%+.0f"),
    },
)

# Mouvement de budget : d'où vient l'argent, où il va, combien
mouvements = []

for ligne in reco.sort_values("change_eur").itertuples():
    if ligne.change_eur < -1:
        mouvements.append(
            f"{euros(abs(ligne.change_eur))} de moins sur {ligne.channel} "
            f"({ligne.change_pct:+.0f} %)"
        )
    elif ligne.change_eur > 1:
        mouvements.append(
            f"{euros(ligne.change_eur)} de plus sur {ligne.channel} "
            f"({ligne.change_pct:+.0f} %)"
        )

if mouvements:
    st.write(" · ".join(mouvements))
else:
    st.write("Votre répartition est déjà proche de l'optimum calculé.")

# Stabilité : le sens du mouvement tient-il sous d'autres hypothèses de saturation
try:
    stabilite = check_stability(channels, total_budget, min_share=min_share, max_share=max_share)
except RuntimeError:
    stabilite = None

if stabilite is None:
    pass
elif overall_verdict(stabilite) == "incertain":
    incertains = stabilite.loc[~stabilite["stable"], "channel"]
    st.warning(
        f"Résultat incertain pour {', '.join(incertains)} : selon la vitesse "
        "à laquelle ce canal s'essouffle, le calcul conseille tantôt de monter, "
        "tantôt de descendre."
    )
else:
    st.caption(
        "Calcul refait en supposant que les canaux s'essoufflent plus ou moins vite. "
        "La direction conseillée reste la même."
    )
    

# Canaux arrêtés par la limite, et non par le calcul
aux_bornes = reco.loc[reco["change_pct"].abs() >= amplitude - 0.1, "channel"]

if len(aux_bornes):
    st.info(
        f"Arrivés à la limite de ±{amplitude} % : {', '.join(aux_bornes)}. "
        "Le calcul irait plus loin sans elle."
    )

# Limites : visibles sans clic, c'est ce qui rend l'outil crédible
st.subheader("Limites")

st.markdown(
    "- Vos chiffres portent l'attribution de chaque régie, le plus souvent en last-click. "
    "Sur un jeu de 240 000 parcours, changer de modèle déplaçait au plus 1,2 point de crédit, "
    "sans jamais modifier le classement des canaux.\n"
    "- Si deux régies revendiquent la même vente, votre chiffre d'affaires est surestimé.\n"
    "- Le modèle suppose que chaque euro supplémentaire rapporte un peu moins "
    "que le précédent, au même rythme sur tous les canaux. "
    "Cette hypothèse n'est pas vérifiée sur vos données.\n"
    "- La limite que vous fixez avec le curseur est un garde-fou, elle ne sort pas du calcul.\n"
)

# Retours des testeurs : trois questions, sans compte Google
FORM_URL = (
    "https://docs.google.com/forms/d/e/"
    "1FAIpQLSeldUlfKJklxpCXen4N5rtnmRp7-qt_lssTJWm1sPFYj88toA/viewform"
)

st.divider()
st.write("Cet outil vous a servi, ou il vous manque quelque chose ?")
st.link_button("Donner mon avis en une minute", FORM_URL)