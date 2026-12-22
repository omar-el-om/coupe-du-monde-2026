"""Exécute tout le projet : python src/pipeline.py"""
import numpy as np
import pandas as pd
import config as C
from donnees import charger_matchs, controle_qualite, resultat
from elo import calculer_elo
from modele import (ModeleLogistique, ModelePoisson, ModeleReference, evaluer, log_loss_par_match)
from tournoi import EQUIPES, simuler

MODELES = {"Référence naïve": ModeleReference, "Logistique": ModeleLogistique, "Poisson": ModelePoisson}


def avant(matchs, date, inclus=False):
    d = pd.Timestamp(date)
    return matchs[matchs["date"] <= d] if inclus else matchs[matchs["date"] < d]


def preparer(matchs, date, inclus=False):
    """Elo figé à une date + jeu d'apprentissage antérieur à cette date."""
    m, elo = calculer_elo(avant(matchs, date, inclus))
    return m[m["date"] >= C.DEBUT_APPRENTISSAGE], elo


def matchs_du_mondial(matchs, annee):
    return matchs[(matchs["tournament"] == "FIFA World Cup") & (matchs["date"].dt.year == annee)]


def predire(modele, elo, m):
    dom = (~m["neutral"].astype(bool)).to_numpy().astype(float)
    return modele.probas(m["home_team"].map(elo).to_numpy(), m["away_team"].map(elo).to_numpy(), dom, 0)


def backtest(matchs):
    """Prédit 4 Mondiaux passés, chacun avec les seules données antérieures."""
    lignes = []
    for annee, debut in C.MONDIAUX_TEST.items():
        train, elo = preparer(matchs, debut)
        test = matchs_du_mondial(matchs, annee)
        y = resultat(test["home_score"], test["away_score"]).to_numpy()
        for nom, classe in MODELES.items():
            lignes.append({"mondial": annee, "modele": nom, "matchs": len(test),
                           **evaluer(predire(classe().fit(train), elo, test), y)})
    return pd.DataFrame(lignes)


def stades_reels(matchs):
    """Nombre de tours atteints par chaque équipe en 2026 (0 = éliminée en groupe, 6 = championne)."""
    ko = matchs_du_mondial(matchs, 2026)
    ko = ko[ko["date"] >= "2026-06-28"]
    # Bornes de dates de chaque tour ; la petite finale (18 juillet) est exclue.
    tours = [("2026-06-28", "2026-07-03"), ("2026-07-04", "2026-07-07"), ("2026-07-09", "2026-07-11"),
             ("2026-07-14", "2026-07-15"), ("2026-07-19", "2026-07-19")]
    niveau = dict.fromkeys(EQUIPES, 0)
    for k, (a, b) in enumerate(tours, start=1):
        t = ko[ko["date"].between(a, b)]
        for e in [*t["home_team"], *t["away_team"]]:
            niveau[e] = k
    f = ko[ko["date"] == "2026-07-19"].iloc[0]
    niveau[f["home_team"] if f["home_score"] > f["away_score"] else f["away_team"]] = 6
    return pd.Series(niveau, name="niveau_reel")


def main():
    C.PROCESSED.mkdir(parents=True, exist_ok=True)
    matchs = charger_matchs()
    controle_qualite(matchs).to_csv(C.PROCESSED / "controle_qualite.csv")

    # 1. Choix du modèle sur les Mondiaux 2010 à 2022
    bt = backtest(matchs)
    bt.to_csv(C.PROCESSED / "backtest.csv", index=False)
    print(bt.groupby("modele")[["exactitude", "log_loss", "rps"]].mean().round(4), "\n")

    # 2. Prévision 2026 : aucune donnée après la coupure
    train, elo = preparer(matchs, C.DATE_COUPURE, inclus=True)
    assert train["date"].max() <= pd.Timestamp(C.DATE_COUPURE)
    modele = ModelePoisson().fit(train)
    print("Coefficients Poisson :", modele.reg.intercept_.round(3), modele.reg.coef_.round(3))
    sim = simuler(elo, modele, C.N_SIMULATIONS, C.GRAINE)

    # 3. Confrontation aux vrais résultats (données de juin-juillet 2026)
    eq = sim.join(stades_reels(matchs))
    eq.insert(0, "elo", eq.index.map(elo))
    eq.insert(0, "groupe", [next(g for g, l in C.GROUPES.items() if e in l) for e in eq.index])
    eq.insert(0, "nom", eq.index.map(C.NOMS_FR))
    eq["rang_prevu"] = range(1, 49)
    eq.to_csv(C.PROCESSED / "probabilites_2026.csv")
    print(eq.head(12).round(3).to_string(), "\n")

    reels = matchs_du_mondial(matchs, 2026)
    y = resultat(reels["home_score"], reels["away_score"]).to_numpy()
    scores, pertes = [], {}
    for nom, classe in MODELES.items():
        p = predire(classe().fit(train), elo, reels)
        scores.append({"modele": nom, "matchs": len(reels), **evaluer(p, y)})
        pertes[nom] = log_loss_par_match(p, y)
        if nom == "Poisson":
            dom = (~reels["neutral"].astype(bool)).to_numpy().astype(float)
            l1, l2 = modele.buts_attendus(reels["home_team"].map(elo), reels["away_team"].map(elo), dom, 0)
            pred = pd.DataFrame({
                "date": reels["date"].dt.date, "phase": np.where(reels["date"] < "2026-06-28", "Groupes", "Phase finale"),
                "equipe_1": reels["home_team"].map(C.NOMS_FR), "equipe_2": reels["away_team"].map(C.NOMS_FR),
                "p_victoire_1": p[:, 0], "p_nul": p[:, 1], "p_victoire_2": p[:, 2],
                "buts_attendus_1": l1, "buts_attendus_2": l2,
                "buts_reels_1": reels["home_score"], "buts_reels_2": reels["away_score"],
                "issue_prevue": np.array(["Victoire 1", "Nul", "Victoire 2"])[p.argmax(1)],
                "issue_reelle": np.array(["Victoire 1", "Nul", "Victoire 2"])[y],
                "proba_issue_reelle": p[np.arange(len(y)), y]})
            pred["correct"] = (pred["issue_prevue"] == pred["issue_reelle"]).astype(int)
            pred.to_csv(C.PROCESSED / "predictions_matchs_2026.csv", index=False)
    scores = pd.DataFrame(scores)
    scores.to_csv(C.PROCESSED / "evaluation_2026.csv", index=False)
    print(scores.round(4).to_string(), "\n")
    # Intervalle bootstrap du gain de log loss face à la référence
    gain = pertes["Référence naïve"] - pertes["Poisson"]
    rng = np.random.default_rng(C.GRAINE)
    boot = rng.choice(gain, (10_000, len(gain))).mean(1)
    pd.Series({"gain_moyen": gain.mean(), "ic95_bas": np.quantile(boot, .025),
               "ic95_haut": np.quantile(boot, .975)}).to_csv(C.PROCESSED / "gain_log_loss.csv", header=["valeur"])
    print("gain log loss", gain.mean().round(3), np.quantile(boot, [.025, .975]).round(3))

    # Équipes bien placées à chaque stade
    couv = [{"stade": s, "places": k, "bien_predites": int((eq.nlargest(k, s)["niveau_reel"] >= i).sum())}
            for i, (s, k) in enumerate(zip(C.STADES, [32, 16, 8, 4, 2, 1]), start=1)]
    pd.DataFrame(couv).to_csv(C.PROCESSED / "stades_bien_predits.csv", index=False)
    print(pd.DataFrame(couv), "\n")

    # 4. Sensibilité aux hypothèses
    sens = []
    for coupure in ["2025-12-31", C.DATE_COUPURE, "2026-06-10"]:
        tr, el = preparer(matchs, coupure, inclus=True)
        mo = ModelePoisson().fit(tr)
        for inc in (0, 50, 100):
            r = simuler(el, mo, C.N_SIMULATIONS, C.GRAINE, inc)["titre"]
            for e in eq.index[:6]:
                sens.append({"coupure": coupure, "incertitude_elo": inc, "equipe": C.NOMS_FR[e], "p_titre": r[e]})
    sens = pd.DataFrame(sens)
    sens.to_csv(C.PROCESSED / "sensibilite.csv", index=False)
    print(sens.pivot_table(index=["coupure", "incertitude_elo"], columns="equipe", values="p_titre").round(3))

    # 5. Historique Elo des 48 équipes, pour Power BI et les graphiques
    m, _ = calculer_elo(avant(matchs, C.DATE_COUPURE, True))
    m = m[m["date"] >= "2018-01-01"]
    h = pd.concat([m[["date", f"{c}_team", f"elo_{c}"]].set_axis(["date", "equipe", "elo"], axis=1) for c in ("home", "away")])
    h = h[h["equipe"].isin(EQUIPES)]
    h["mois"] = h["date"].dt.to_period("M").dt.to_timestamp()
    h = h.sort_values("date").groupby(["equipe", "mois"], as_index=False)["elo"].last()
    h["equipe"] = h["equipe"].map(C.NOMS_FR)
    h.to_csv(C.PROCESSED / "historique_elo.csv", index=False)


if __name__ == "__main__":
    main()
