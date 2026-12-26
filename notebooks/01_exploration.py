import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _(
    BUDGET_TOTAL,
    allocation,
    calibrate_response_curves,
    canaux_time_decay,
    comparaison,
    dossier_data,
    impressions,
    mo,
    optimize_budget,
    pd,
):
    # Sensibilité de la recommandation à l'exposant de saturation
    sensibilite = pd.concat(
        [
            optimize_budget(canaux_time_decay, total_budget=50000.0, alpha=a)
            .assign(alpha=a)
            for a in [0.6, 0.8, 0.95]
        ],
        ignore_index=True,
    )

    sensibilite.pivot(index="channel", columns="alpha", values="change_pct").round(2)

    # Gain de revenu selon l'exposant
    def gain_pour_alpha(a: float) -> dict:
        courbes_a = calibrate_response_curves(canaux_time_decay, alpha=a)
        k_a = courbes_a["k"].to_numpy()
        alloc_a = optimize_budget(canaux_time_decay, total_budget=50000.0, alpha=a)
        actuel = (k_a * alloc_a["current_budget"].to_numpy() ** a).sum()
        optimise = (k_a * alloc_a["recommended_budget"].to_numpy() ** a).sum()
        return {"alpha": a, "gain_eur": optimise - actuel, "gain_pct": optimise / actuel - 1}

    pd.DataFrame([gain_pour_alpha(a) for a in [0.6, 0.8, 0.95]]).round(4)

    # Budget réparti selon des CPM différenciés, hypothèse de scénario
    CPM = {
        "Paid Search": 25.0,
        "Online Video": 15.0,
        "Instagram": 9.0,
        "Facebook": 8.0,
        "Online Display": 4.0,
    }

    budget_cpm = impressions[["channel", "impressions"]].copy()
    budget_cpm["cpm"] = budget_cpm["channel"].map(CPM)
    budget_cpm["cout_brut"] = budget_cpm["impressions"] / 1000 * budget_cpm["cpm"]
    budget_cpm["budget"] = budget_cpm["cout_brut"] / budget_cpm["cout_brut"].sum() * BUDGET_TOTAL

    budget_cpm[["channel", "impressions", "cpm", "budget"]].round(2)

    # ROAS et allocation recommandée sous CPM différenciés
    canaux_cpm = (
        comparaison[comparaison["modele"] == "time_decay"][["channel", "value"]]
        .merge(budget_cpm[["channel", "budget"]], on="channel")
    )
    canaux_cpm["roas"] = canaux_cpm["value"] / canaux_cpm["budget"]

    allocation_cpm = optimize_budget(canaux_cpm, total_budget=50000.0, alpha=0.8)
    canaux_cpm.round(2).merge(allocation_cpm.round(2), on="channel")

    # Allocation sous CPM différenciés, avec des bornes élargies
    allocation_cpm_large = optimize_budget(
        canaux_cpm, total_budget=50000.0, alpha=0.8, min_share=0.25, max_share=4.0
    )
    allocation_cpm_large.round(2)

    # Gain sous CPM différenciés, bornes d'origine
    courbes_cpm = calibrate_response_curves(canaux_cpm, alpha=0.8)
    k_cpm = courbes_cpm["k"].to_numpy()

    actuel_cpm = (k_cpm * allocation_cpm["current_budget"].to_numpy() ** 0.8).sum()
    optimise_cpm = (k_cpm * allocation_cpm["recommended_budget"].to_numpy() ** 0.8).sum()

    mo.md(f"""
    - Revenu actuel modélisé : {actuel_cpm:,.0f}
    - Revenu après réallocation : {optimise_cpm:,.0f}
    - Gain : {optimise_cpm - actuel_cpm:,.0f} soit {(optimise_cpm / actuel_cpm - 1):.2%}
    """)

    # Export des résultats de l'optimisation
    allocation_time_decay = allocation.assign(scenario="CPM uniforme")
    allocation_cpm_scenario = allocation_cpm.assign(scenario="CPM différenciés")

    recommandations = pd.concat(
        [allocation_time_decay, allocation_cpm_scenario], ignore_index=True
    )
    recommandations.to_csv(dossier_data / "budget_recommendation.csv", index=False)
    sensibilite.to_csv(dossier_data / "sensitivity_alpha.csv", index=False)

    "Deux fichiers exportés"

    # Synthèse de l'analyse de sensibilité
    mo.md(
        """
        ## Sensibilité et scénario de coûts

        ### Sensibilité à l'exposant de saturation

        L'exposant de 0,8 est une convention. Trois valeurs testées, en variation du
        budget de chaque canal :

        | Canal | α = 0,6 | α = 0,8 | α = 0,95 |
        |---|---|---|---|
        | Paid Search | +2,6 % | +5,3 % | +25,5 % |
        | Instagram | +0,5 % | +0,6 % | -1,2 % |
        | Online Video | -0,3 % | -0,6 % | -5,0 % |
        | Facebook | -1,0 % | -2,0 % | -12,2 % |
        | Online Display | -3,0 % | -6,0 % | -15,0 % |

        Le sens des recommandations tient pour quatre canaux sur cinq, mais
        l'ampleur varie d'un facteur dix. Instagram change même de signe. Sans
        mesure réelle de la saturation, l'ampleur de la recommandation reste donc
        indéterminée.

        Le gain, lui, reste dérisoire quel que soit l'exposant : 4 euros à 0,6,
        11 euros à 0,8, 60 euros à 0,95.

        ### Scénario à coûts différenciés

        Le scénario précédent suppose un coût par impression identique sur tous les
        canaux, ce qui écrase les écarts de ROAS. Un second scénario applique des
        CPM plausibles mais fictifs : Paid Search 25 euros, Online Video 15,
        Instagram 9, Facebook 8, Online Display 4.

        Les ROAS s'étalent alors de 1,19 à 7,32, contre 2,19 à 2,23 auparavant.
        L'optimiseur réalloue massivement : Facebook et Online Display doublent,
        Paid Search perd la moitié de son budget. **Le gain atteint 27 464 euros,
        soit 24,9 % du revenu modélisé.**

        Trois canaux butent sur les bornes de 50 % et 200 %. En les élargissant à
        25 % et 400 %, Paid Search et Online Video tombent encore à -75 %, et Online
        Display monte à +300 %. Les bornes, et non la courbe de saturation,
        déterminent donc l'ampleur de la recommandation.

        ### Ce que ces deux scénarios établissent

        La valeur d'une optimisation budgétaire dépend de l'hétérogénéité des coûts
        entre canaux. À coûts identiques, il n'y a rien à gagner. À coûts
        différenciés, le gain atteint un quart du revenu.

        Le chiffre de 27 464 euros illustre un mécanisme, il ne mesure rien. Son
        obtention suppose des coûts par canal que les données ne contiennent pas.
        Appliquer cette méthode demanderait deux mesures préalables : le coût réel
        par canal, et la courbe de réponse de chacun.
        """
    )


@app.cell
def _(comparaison, impressions, mo):
    # Préparation des données pour l'optimiseur
    canaux_time_decay = (
        comparaison[comparaison["modele"] == "time_decay"][["channel", "value"]]
        .merge(impressions[["channel", "budget"]], on="channel")
    )
    canaux_time_decay

    # Allocation recommandée sous time-decay
    from src.optimization.budget_optimizer import optimize_budget

    allocation = optimize_budget(canaux_time_decay, total_budget=50000.0, alpha=0.8)
    allocation.round(2)

    # Gain de revenu attendu de la réallocation
    from src.optimization.budget_optimizer import calibrate_response_curves

    courbes = calibrate_response_curves(canaux_time_decay, alpha=0.8)
    k = courbes["k"].to_numpy()

    revenu_actuel = (k * allocation["current_budget"].to_numpy() ** 0.8).sum()
    revenu_optimise = (k * allocation["recommended_budget"].to_numpy() ** 0.8).sum()

    mo.md(f"""
    - Revenu actuel modélisé : {revenu_actuel:,.0f}
    - Revenu après réallocation : {revenu_optimise:,.0f}
    - Gain : {revenu_optimise - revenu_actuel:,.0f} soit {(revenu_optimise / revenu_actuel - 1):.2%}
    """)

    # Synthèse de l'optimiseur de budget
    mo.md(
        """
        ## Optimiseur de budget

        L'optimiseur cherche la répartition des 50 000 euros qui maximise le revenu
        total attribué. Sans hypothèse de saturation, le calcul serait trivial : le
        canal au meilleur ROAS prendrait tout. Une courbe à rendements décroissants
        corrige cela, de la forme `revenu = k × dépense^0,8`, avec un coefficient
        calibré pour passer par le point observé de chaque canal.

        Deux contraintes encadrent la recherche : la somme des dépenses reste à
        50 000 euros, et chaque canal garde entre 50 % et 200 % de son budget actuel.
        L'optimiseur a convergé sans atteindre ces bornes.

        | Canal | Budget actuel | Recommandé | Écart | Variation |
        |---|---|---|---|---|
        | Facebook | 14 975 | 14 675 | -300 | -2,0 % |
        | Paid Search | 12 906 | 13 591 | +686 | +5,3 % |
        | Online Video | 9 655 | 9 594 | -62 | -0,6 % |
        | Instagram | 6 410 | 6 446 | +36 | +0,6 % |
        | Online Display | 6 055 | 5 694 | -360 | -6,0 % |

        **Gain attendu : 11 euros, soit 0,01 % du revenu modélisé.** Ce chiffre est
        le résultat, pas un échec du calcul. L'optimisation ne rapporte que si les
        canaux diffèrent, or les cinq ROAS s'étalent de 2,19 à 2,23 sous time-decay,
        soit 2 % d'écart.

        Cette uniformité découle de l'hypothèse de répartition : en allouant le
        budget au prorata des impressions, on suppose un coût par impression
        identique partout. Comme les conversions suivent à peu près la diffusion,
        les ROAS s'égalisent avant même le calcul. L'allocation de départ se trouve
        donc déjà proche de l'optimum de ce modèle.

        **Limites** → aucune dépense ne figure dans les données. Le budget, sa
        répartition, l'exposant de saturation et les bornes relèvent tous d'une
        hypothèse. Le résultat montre une méthode d'arbitrage, pas une vérité sur
        ce marché.
        """
    )
    return (
        allocation,
        calibrate_response_curves,
        canaux_time_decay,
        optimize_budget,
    )


@app.cell
def _(comparaison, df_parcours, mo):
    # Répartition du budget simulé au prorata des impressions
    BUDGET_TOTAL = 50000.0

    impressions = (
        df_parcours[df_parcours["interaction"] == "impression"]
        .groupby("channel")
        .size()
        .rename("impressions")
        .reset_index()
    )
    impressions["part_impressions"] = impressions["impressions"] / impressions["impressions"].sum()
    impressions["budget"] = impressions["part_impressions"] * BUDGET_TOTAL

    impressions

    # ROAS par canal et par modèle
    roas = (
        comparaison.merge(impressions[["channel", "budget"]], on="channel")
        .assign(roas=lambda d: d["value"] / d["budget"])
    )

    roas.pivot(index="channel", columns="modele", values="roas").round(2)

    # Écart de ROAS entre le modèle le plus favorable et le moins favorable
    table_roas = roas.pivot(index="channel", columns="modele", values="roas")
    table_roas["amplitude"] = table_roas.max(axis=1) - table_roas.min(axis=1)
    table_roas.round(3).sort_values("amplitude", ascending=False)

    # Export des crédits et des ROAS
    dossier_data = mo.notebook_dir() / ".." / "data" / "processed"

    comparaison.to_csv(dossier_data / "channel_credit_by_model.csv", index=False)
    roas.to_csv(dossier_data / "roas_by_channel_model.csv", index=False)
    impressions.to_csv(dossier_data / "channel_budget.csv", index=False)

    "Trois fichiers exportés"

    # Synthèse du ROAS par canal et par modèle
    mo.md(
        """
        ## ROAS par canal et par modèle

        Le fichier ne contient aucune dépense. Le budget de 50 000 euros est donc un
        scénario simulé, réparti au prorata des impressions de chaque canal :
        Facebook 14 975 euros, Paid Search 12 906, Online Video 9 655, Instagram
        6 410, Online Display 6 055. Les conversions sont exclues de ce décompte,
        une conversion n'étant pas une diffusion payée.

        Cette répartition suppose un coût par impression identique sur tous les
        canaux, ce qui n'est pas le cas en pratique. Les ROAS mesurent donc si un
        canal convertit mieux que son volume de diffusion ne le laisse attendre, pas
        sa rentabilité réelle. La devise de la valeur de conversion n'est pas
        précisée par la source, et nous la supposons en euros.

        | Canal | First | Last | Linear | Time-decay | Amplitude |
        |---|---|---|---|---|---|
        | Online Video | 2,095 | 2,218 | 2,180 | 2,201 | 0,124 |
        | Paid Search | 2,303 | 2,195 | 2,262 | 2,231 | 0,108 |
        | Instagram | 2,275 | 2,190 | 2,211 | 2,206 | 0,084 |
        | Facebook | 2,156 | 2,213 | 2,178 | 2,191 | 0,057 |
        | Online Display | 2,216 | 2,196 | 2,181 | 2,188 | 0,035 |

        **Lecture business** → les cinq canaux affichent des ROAS proches, entre 2,09
        et 2,30. Le modèle retenu déplace le ROAS d'un canal de 5,6 % au plus, sur
        Online Video. Paid Search et Instagram atteignent leur ROAS le plus bas sous
        last-click, Online Video son plus haut : le last-click pénalise les canaux
        d'ouverture de parcours et avantage ceux qui concluent.

        **Conséquence sur un arbitrage** → une équipe qui écarterait les canaux sous
        un seuil de 2,15 retiendrait Online Video sous last-click et l'écarterait
        sous first-click. Le modèle change donc la décision, même si l'amplitude
        reste modeste sur ce jeu de données.
        """
    )
    return BUDGET_TOTAL, dossier_data, impressions


@app.cell
def _(
    compute_first_click,
    compute_last_click,
    compute_linear,
    compute_time_decay,
    df_parcours,
    mo,
    parcours,
    pd,
):
    # Effet des doublons sur le crédit par canal
    df_sans_doublons = df_parcours.drop_duplicates(
        subset=["cookie", "time", "interaction", "conversion", "conversion_value", "channel"]
    )

    comparaison_doublons = (
        compute_linear(df_parcours)
        .merge(compute_linear(df_sans_doublons), on="channel", suffixes=("_avec", "_sans"))
    )
    comparaison_doublons["ecart"] = (
        comparaison_doublons["conversions_sans"] - comparaison_doublons["conversions_avec"]
    )
    comparaison_doublons[["channel", "conversions_avec", "conversions_sans", "ecart"]]

    # Contrôle des totaux des quatre modèles
    resultats = {
        "first_click": compute_first_click(parcours),
        "last_click": compute_last_click(parcours),
        "linear": compute_linear(df_parcours),
        "time_decay": compute_time_decay(df_parcours),
    }

    controle = pd.DataFrame(
        [
            {
                "modele": nom,
                "conversions": credit["conversions"].sum(),
                "valeur": credit["value"].sum(),
            }
            for nom, credit in resultats.items()
        ]
    )
    controle

    # Table longue des crédits par canal et par modèle
    comparaison = pd.concat(
        [credit.assign(modele=nom) for nom, credit in resultats.items()],
        ignore_index=True,
    )
    comparaison["part"] = comparaison["conversions"] / 17639
    comparaison.head()

    # Graphique des parts de crédit par canal et par modèle
    import matplotlib.pyplot as plt
    import seaborn as sns

    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(data=comparaison, x="channel", y="part", hue="modele", ax=ax)
    ax.set_xlabel("")
    ax.set_ylabel("Part du crédit total")
    ax.set_title("Les quatre modèles attribuent des parts très proches")
    ax.legend(title="Modèle")
    fig

    # Écart de chaque modèle au last-click, en points de pourcentage
    reference = comparaison[comparaison["modele"] == "last_click"][["channel", "part"]]
    ecarts = comparaison.merge(reference, on="channel", suffixes=("", "_ref"))
    ecarts["ecart_pp"] = (ecarts["part"] - ecarts["part_ref"]) * 100
    ecarts = ecarts[ecarts["modele"] != "last_click"]

    fig2, ax2 = plt.subplots(figsize=(9, 4))
    sns.barplot(data=ecarts, x="channel", y="ecart_pp", hue="modele", ax=ax2)
    ax2.axhline(0, color="black", linewidth=0.8)
    ax2.set_xlabel("")
    ax2.set_ylabel("Écart au last-click (points)")
    ax2.set_title("Le last-click sous-estime Paid Search de 1,2 point au plus")
    ax2.legend(title="Modèle")
    fig2

    # Enregistrement des deux figures
    dossier = mo.notebook_dir() / ".." / "visualizations"
    fig.savefig(dossier / "credit_by_model.png", dpi=150, bbox_inches="tight")
    fig2.savefig(dossier / "gap_to_last_click.png", dpi=150, bbox_inches="tight")
    "Figures enregistrées"

    # Synthèse de la comparaison des modèles
    mo.md(
        """
        ## Comparaison des quatre modèles

        Les quatre modèles attribuent chacun 17 639 conversions et 110 231 de valeur,
        conformément au fichier. Aucun ne crée ni ne perd de crédit.

        **Le classement des canaux ne change jamais.** Facebook arrive premier dans
        les quatre modèles, Online Display dernier. Un annonceur qui hiérarchise ses
        canaux obtient le même ordre, quel que soit le modèle retenu.

        **L'écart maximal atteint 1,2 point de part de crédit**, entre le last-click
        et le first-click sur Paid Search. Rapporté au budget simulé de 50 000 euros,
        cet écart représente environ 600 euros de réallocation.

        **L'écart suit une structure cohérente.** Le last-click sous-estime Paid Search
        et surestime Online Video, et les trois autres modèles corrigent dans le même
        sens. Le time-decay reste le plus proche du last-click, ce qui découle de sa
        pondération en faveur des contacts récents.

        Deux caractéristiques du fichier expliquent la faiblesse de ces écarts : 42 %
        des parcours convertis ne comptent qu'un seul contact, et l'historique se
        limite à juillet 2018. Des parcours plus longs creuseraient les différences.

        **Effet des doublons** — le retrait des 4 145 impressions en double déplace au
        plus 2,8 conversions, soit 0,12 % du crédit d'un canal. Les doublons sont
        conservés dans l'analyse.
        """
    )
    return (comparaison,)


@app.cell
def _(df_parcours, mo):
    # Crédit par canal selon le modèle linear
    from src.attribution.linear import compute_linear

    compute_linear(df_parcours)

    # Crédit par canal selon le modèle time-decay
    from src.attribution.time_decay import compute_time_decay

    compute_time_decay(df_parcours)

    # Synthèse des modèles multi-touch
    mo.md(
        """
        ## Linear et time-decay

        Deux modèles multi-touch : ils répartissent la conversion entre tous les
        contacts du parcours, au lieu de l'attribuer à un seul canal. Le linear
        donne une part égale à chaque contact. Le time-decay pondère par la
        proximité temporelle, avec une demi-vie de 7 jours : un contact vieux de
        7 jours pèse la moitié d'un contact survenu au moment de la conversion.

        Cette demi-vie est une hypothèse, pas une valeur observée. Le fichier
        couvre 31 jours, ce qui borne les valeurs plausibles. Une analyse de
        sensibilité testera d'autres valeurs.

        Les quatre modèles totalisent bien 17 639 conversions et 110 231 de valeur.

        | Canal | First | Last | Linear | Time-decay | Amplitude |
        |---|---|---|---|---|---|
        | Facebook | 5 177 | 5 301 | 5 219 | 5 249 | 124 |
        | Paid Search | 4 757 | 4 547 | 4 681 | 4 617 | 210 |
        | Online Video | 3 216 | 3 408 | 3 349 | 3 382 | 192 |
        | Instagram | 2 329 | 2 244 | 2 265 | 2 260 | 85 |
        | Online Display | 2 160 | 2 139 | 2 124 | 2 130 | 36 |

        **Lecture business** — l'écart maximal entre modèles atteint 210 conversions
        sur Paid Search, soit 4,4 % de son crédit. Les autres canaux restent sous 4 %,
        et le classement ne bouge jamais. Sur ce jeu de données, le modèle retenu ne
        change donc pas l'arbitrage budgétaire.

        Deux caractéristiques du fichier expliquent ce résultat : 42 % des parcours
        convertis ne comptent qu'un seul contact, et l'historique se limite à un mois.
        Des parcours plus longs produiraient des écarts plus marqués.
        """
    )
    return compute_linear, compute_time_decay


@app.cell
def _(mo, parcours):
    # Contrôle du chargement des modèles
    import sys
    sys.path.insert(0, str(mo.notebook_dir() / ".."))

    from src.attribution.first_click import compute_first_click
    from src.attribution.last_click import compute_last_click

    compute_first_click(parcours)

    # Crédit par canal selon le modèle last-click
    compute_last_click(parcours)

    # Synthèse des modèles single-touch
    mo.md(
        """
        ## First-click et last-click

        Deux modèles single-touch : ils attribuent la conversion entière à un seul
        canal. Le first-click crédite le canal de découverte, le last-click celui
        qui précède immédiatement l'achat. Les deux totalisent 17 639 conversions
        et 110 231 de valeur, conformes aux chiffres du fichier.

        | Canal | First-click | Last-click | Écart |
        |---|---|---|---|
        | Facebook | 5 177 | 5 301 | +124 |
        | Paid Search | 4 757 | 4 547 | -210 |
        | Online Video | 3 216 | 3 408 | +192 |
        | Instagram | 2 329 | 2 244 | -85 |
        | Online Display | 2 160 | 2 139 | -21 |

        **Lecture business** — le classement des canaux ne change pas d'un modèle à
        l'autre, et les écarts restent sous 5 % du crédit de chaque canal. Paid Search
        perd le plus en last-click, Online Video gagne le plus. L'explication tient
         aux 42 % de parcours convertis qui ne comptent qu'un seul contact : premier
        et dernier canal y sont le même, donc les deux modèles donnent le même
        résultat sur cette part du total.
        """
    )
    return compute_first_click, compute_last_click


@app.cell
def _(df, mo, pd):
    ## Conversion de time en date, puis tri par cookie et par date
    df_trie = df.copy()
    df_trie["time"] = pd.to_datetime(df_trie["time"])
    df_trie = df_trie.sort_values(["cookie", "time"]).reset_index(drop=True)
    #df_trie.dtypes


    ## Contrôle des valeurs manquantes, des doublons et de la période couverte
    #print(df_trie.isna().sum())
    #print("Doublons :", df_trie.duplicated().sum())
    #print(df_trie["time"].min(), df_trie["time"].max())

    ## Types d'interaction des lignes en double, hors première occurrence
    #copies = df_trie[df_trie.duplicated()]
    #copies["interaction"].value_counts()

    ## Aperçu de lignes en double avec leur première occurrence
    #df_trie[df_trie.duplicated(keep=False)].head(8)

    ## Nature des lignes en double, hors première occurrence
    #doublons = df_trie[df_trie.duplicated()]
    #print(doublons["interaction"].value_counts())
    #print("Conversions en double :", (doublons["conversion"] == 1).sum())

    ## Identifiant de parcours : un parcours se termine à chaque conversion
    conv_avant = df_trie.groupby("cookie")["conversion"].cumsum() - df_trie["conversion"]
    df_parcours = df_trie.assign(parcours_id=df_trie["cookie"] + "_" + conv_avant.astype(str))
    df_parcours[["cookie", "time", "interaction", "channel", "parcours_id"]].head(8)

    ## Table des parcours : une ligne par parcours
    parcours = df_parcours.groupby("parcours_id").agg(
        cookie=("cookie", "first"),
        nb_contacts=("channel", "size"),
        canaux=("channel", " > ".join),
        converti=("conversion", "max"),
        valeur=("conversion_value", "sum"),
        debut=("time", "min"),
        fin=("time", "max"),
    ).reset_index()

    #print(parcours.shape)
    #print("Parcours convertis :", parcours["converti"].sum())
    #print("Valeur totale :", parcours["valeur"].sum())
    #parcours.head(5)

    ## Cinq parcours convertis
    exemples = parcours[parcours["converti"] == 1].head(5)
    exemples[["parcours_id", "nb_contacts", "canaux", "valeur"]]

    ## Cinq parcours convertis
    exemples = parcours[parcours["converti"] == 1].head(5)
    exemples[["parcours_id", "nb_contacts", "canaux", "valeur"]]

    ## Lignes brutes du premier parcours converti
    premier = exemples["parcours_id"].iloc[0]
    df_parcours[df_parcours["parcours_id"] == premier][["time", "interaction", "channel", "conversion"]]

    ## Six dernières lignes du parcours converti de 24 contacts
    long = df_parcours[df_parcours["parcours_id"] == exemples["parcours_id"].iloc[3]]
    long[["time", "interaction", "channel", "conversion"]].tail(6)
    #print(long[["time", "interaction", "channel", "conversion"]].tail(6).to_string())

    ## Part des parcours convertis réduits à un seul contact
    #print((parcours.loc[parcours["converti"] == 1, "nb_contacts"] == 1).mean())

    # Export de la table des parcours
    chemin = mo.notebook_dir() / ".." / "data" / "processed" / "journeys.csv"
    parcours.to_csv(chemin, index=False)
    #print(parcours.shape, "lignes exportées")

    # Synthèse des constats de l'exploration
    mo.md(
        """
        ## Constats de l'exploration

        **Données** : 586 737 interactions, 240 108 cookies, juillet 2018 (31 jours).
        Aucune valeur manquante. 5 canaux : Facebook, Paid Search, Online Video,
        Instagram, Online Display.

        **Doublons** : 4 145 lignes en double, toutes des impressions, aucune conversion.
        Conservées : impossible de trancher entre double affichage réel et doublon de
        journal. Effet à tester lors de la comparaison des modèles.

        **Parcours** : 240 108 parcours pour 240 108 cookies, donc un seul parcours par
        cookie : aucune interaction ne suit une conversion. 17 639 parcours convertis,
        chiffre conforme au total des conversions du fichier.

        **Ligne de conversion** : elle porte son propre canal et ne double pas le contact
        précédent. 42 % des parcours convertis tiennent en un seul contact. Les quatre
        modèles donneront donc le même crédit dans ces cas, et les écarts se joueront sur
        les 58 % restants.

        **Valeur** : 110 231 au total sur les parcours convertis. La source ne précise pas
        la devise, point à signaler au moment du calcul des ROAS.
        """
    )
    return df_parcours, parcours


@app.cell
def _():

    import marimo as mo
    import pandas as pd

    # Chargement du fichier de données dans un tableau pandas
    df = pd.read_csv(mo.notebook_dir() / ".." / "data" / "raw" / "attribution_data.csv")
    df.shape

    # Ventilation des interactions par canal
    df["channel"].value_counts()

    # Nombre de cookies uniques, donc de parcours possibles
    df["cookie"].nunique()

    # Ventilation des lignes par type d'interaction
    df["interaction"].value_counts()

    # Nombre total de conversions
    df["conversion"].sum()
    return df, mo, pd


@app.cell
def _():
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
