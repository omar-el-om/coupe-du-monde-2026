"""Chargement, contrôle et nettoyage des matchs internationaux."""
import pandas as pd
from config import RAW


def charger_matchs():
    """Matchs triés par date, limités aux équipes ayant déjà disputé un Mondial
    ou ses qualifications (on écarte les sélections régionales non affiliées)."""
    m = pd.read_csv(RAW / "results.csv", parse_dates=["date"])
    m = m.dropna(subset=["home_score", "away_score"])
    officiels = m[m["tournament"].isin(["FIFA World Cup", "FIFA World Cup qualification"])]
    equipes = set(officiels["home_team"]) | set(officiels["away_team"])
    m = m[m["home_team"].isin(equipes) & m["away_team"].isin(equipes)]
    return m.sort_values("date", kind="stable").reset_index(drop=True)


def controle_qualite(m):
    """Résumé des contrôles, à lire avant toute analyse."""
    return pd.Series({
        "matchs": len(m),
        "équipes": len(set(m["home_team"]) | set(m["away_team"])),
        "valeurs manquantes": int(m.isna().sum().sum()),
        "lignes strictement identiques": int(m.duplicated().sum()),
        "scores négatifs": int((m[["home_score", "away_score"]] < 0).sum().sum()),
        "équipe jouant contre elle-même": int((m["home_team"] == m["away_team"]).sum()),
        "premier match": str(m["date"].min().date()),
        "dernier match": str(m["date"].max().date()),
    }, name="valeur")


def resultat(buts1, buts2):
    """0 = victoire équipe 1, 1 = nul, 2 = victoire équipe 2."""
    return (buts1 == buts2) * 1 + (buts1 < buts2) * 2
