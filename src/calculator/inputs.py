"""Validation of the calculator's user input."""

import pandas as pd

MIN_CHANNELS = 2
MAX_CHANNELS = 6


def build_channel_table(rows: pd.DataFrame, average_basket: float) -> pd.DataFrame:
    """Turn the form's rows into the table the optimizer expects.

    Args:
        rows: One row per channel, with columns `channel`, `spend` and `sales`.
        average_basket: Average order value in euros.

    Returns:
        A table with columns `channel`, `budget` and `value`.

    Raises:
        ValueError: If the input is missing, out of range or duplicated.
    """
    # Contrôle du panier moyen
    if average_basket is None or average_basket <= 0:
        raise ValueError("Le panier moyen doit être supérieur à 0 €.")

    # Nettoyage des noms de canaux et retrait des lignes sans nom
    cleaned = rows.copy()
    cleaned["channel"] = cleaned["channel"].fillna("").astype(str).str.strip()
    cleaned = cleaned[cleaned["channel"] != ""]

    # Contrôle du nombre de canaux et des doublons
    if len(cleaned) < MIN_CHANNELS:
        raise ValueError("Il faut au moins deux canaux pour comparer.")
    if len(cleaned) > MAX_CHANNELS:
        raise ValueError("Six canaux au maximum.")
    if cleaned["channel"].duplicated().any():
        raise ValueError("Chaque canal doit apparaître une seule fois.")

    # Contrôle des cases vides
    missing_spend = cleaned.loc[cleaned["spend"].isna(), "channel"]
    if len(missing_spend):
        raise ValueError(f"Il manque la dépense de {missing_spend.iloc[0]}.")

    missing_sales = cleaned.loc[cleaned["sales"].isna(), "channel"]
    if len(missing_sales):
        raise ValueError(f"Il manque les ventes de {missing_sales.iloc[0]}.")

    # Contrôle des dépenses et des ventes
    bad_spend = cleaned.loc[cleaned["spend"] <= 0, "channel"]
    if len(bad_spend):
        raise ValueError(f"La dépense de {bad_spend.iloc[0]} doit être supérieure à 0 €.")

    bad_sales = cleaned.loc[cleaned["sales"] < 0, "channel"]
    if len(bad_sales):
        raise ValueError(f"Les ventes de {bad_sales.iloc[0]} ne peuvent pas être négatives.")

    # Conversion vers le tableau attendu par l'optimiseur
    return pd.DataFrame(
        {
            "channel": cleaned["channel"],
            "budget": cleaned["spend"].astype(float),
            "value": cleaned["sales"].astype(float) * average_basket,
        }
    ).reset_index(drop=True)