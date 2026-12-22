"""Classement Elo calculé match par match, selon la formule d'eloratings.net."""
import re
from config import ELO_INITIAL, AVANTAGE_DOMICILE

CONTINENTAUX = {"UEFA Euro", "Copa América", "African Cup of Nations", "AFC Asian Cup", "Gold Cup",
                "CONCACAF Championship", "Oceania Nations Cup", "Confederations Cup"}


def importance(tournoi):
    """Coefficient K : plus la compétition compte, plus le classement bouge."""
    if tournoi == "FIFA World Cup":
        return 60
    if tournoi in CONTINENTAUX:
        return 50
    if tournoi == "Friendly":
        return 20
    if re.search(r"qualification|Nations League", tournoi):
        return 40
    return 30


def score_attendu(ecart):
    return 1 / (1 + 10 ** (-ecart / 400))


def facteur_buts(ecart):
    ecart = abs(ecart)
    return 1.0 if ecart <= 1 else 1.5 if ecart == 2 else (11 + ecart) / 8


def calculer_elo(matchs):
    """Ajoute l'Elo AVANT match des deux équipes (aucune fuite d'information).

    Renvoie (matchs enrichis, dictionnaire des Elo finaux)."""
    elo, avant1, avant2 = {}, [], []
    for m in matchs.itertuples(index=False):
        e1 = elo.get(m.home_team, ELO_INITIAL)
        e2 = elo.get(m.away_team, ELO_INITIAL)
        avant1.append(e1)
        avant2.append(e2)
        attendu = score_attendu(e1 - e2 + (0 if m.neutral else AVANTAGE_DOMICILE))
        d = m.home_score - m.away_score
        reel = 1.0 if d > 0 else 0.5 if d == 0 else 0.0
        delta = importance(m.tournament) * facteur_buts(d) * (reel - attendu)
        elo[m.home_team] = e1 + delta
        elo[m.away_team] = e2 - delta
    return matchs.assign(elo_home=avant1, elo_away=avant2), elo
