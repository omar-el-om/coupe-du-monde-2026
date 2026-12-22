"""Simulation Monte-Carlo du Mondial 2026 (48 équipes, 12 groupes)."""
from itertools import combinations
import numpy as np
import pandas as pd
from config import GROUPES, SEIZIEMES, STADES, SUITE

EQUIPES = [e for g in GROUPES.values() for e in g]
INDICE = {e: i for i, e in enumerate(EQUIPES)}
LETTRES = "ABCDEFGHIJKL"
PAIRES = [(0, 1), (2, 3), (0, 2), (3, 1), (3, 0), (1, 2)]


def affecter_troisiemes(qualifies):
    """Place les 8 meilleurs troisièmes en respectant les groupes autorisés.

    La FIFA fixe une table de 495 cas ; on prend ici la première solution valide."""
    cases = [(n, b[2:]) for n, _, b, _ in SEIZIEMES if b.startswith("3:")]

    def chercher(i, restants):
        if i == len(cases):
            return {}
        n, permis = cases[i]
        for g in restants:
            if g in permis:
                suite = chercher(i + 1, restants.replace(g, ""))
                if suite is not None:
                    return {n: g, **suite}
        return None
    return chercher(0, "".join(qualifies))


TABLE_TROISIEMES = {"".join(c): affecter_troisiemes(c) for c in combinations(LETTRES, 8)}


def simuler(elo, modele, n=10_000, graine=0, incertitude=0.0):
    """Joue n fois le tournoi. Renvoie la probabilité d'atteindre chaque stade.

    incertitude : écart-type (points Elo) de l'aléa ajouté à la force de chaque équipe."""
    rng = np.random.default_rng(graine)
    force = np.array([elo[e] for e in EQUIPES], float) + rng.normal(0, 1, (n, 48)) * incertitude
    lignes = np.arange(n)
    hotes = {p: INDICE[p] for p in ("Mexico", "Canada", "United States")}

    # --- Phase de groupes ---
    pts, diff, bp = (np.zeros((n, 48)) for _ in range(3))
    for g in range(12):
        for a, b in PAIRES:
            i, j = 4 * g + a, 4 * g + b
            l1, l2 = modele.buts_attendus(force[:, i], force[:, j],
                                          float(i in hotes.values()), float(j in hotes.values()))
            b1, b2 = rng.poisson(l1), rng.poisson(l2)
            pts[:, i] += 3 * (b1 > b2) + (b1 == b2)
            pts[:, j] += 3 * (b2 > b1) + (b1 == b2)
            diff[:, i] += b1 - b2
            diff[:, j] += b2 - b1
            bp[:, i] += b1
            bp[:, j] += b2
    # Départage : points, différence de buts, buts marqués, puis tirage au sort.
    cle = pts * 1e6 + diff * 1e3 + bp + rng.random((n, 48)) * 0.5
    ordre = np.argsort(-cle.reshape(n, 12, 4), axis=2) + 4 * np.arange(12)[None, :, None]
    cle3 = np.take_along_axis(cle, ordre[:, :, 2], axis=1)
    top8 = np.sort(np.argsort(-cle3, axis=1)[:, :8], axis=1)
    affect = [TABLE_TROISIEMES["".join(LETTRES[k] for k in t)] for t in top8]

    # --- Tableau final ---
    def duel(x, y, pays):
        dom1, dom2 = (x == hotes[pays]).astype(float), (y == hotes[pays]).astype(float)
        l1, l2 = modele.buts_attendus(force[lignes, x], force[lignes, y], dom1, dom2)
        b1, b2 = rng.poisson(l1), rng.poisson(l2)
        nul = b1 == b2
        b1, b2 = b1 + nul * rng.poisson(l1 / 3), b2 + nul * rng.poisson(l2 / 3)  # 30 min de prolongation
        gagne = np.where(b1 == b2, rng.random(n) < 0.5, b1 > b2)                 # tirs au but : 50/50
        return np.where(gagne, x, y)

    def equipe(code, num):
        if code.startswith("3:"):
            g = np.array([LETTRES.index(a[num]) for a in affect])
            return ordre[lignes, g, 2]
        return ordre[:, LETTRES.index(code[1]), int(code[0]) - 1]

    atteint = np.zeros((48, len(STADES)))
    vainqueurs = {}
    for num, c1, c2, pays in SEIZIEMES:
        x, y = equipe(c1, num), equipe(c2, num)
        atteint[:, 0] += np.bincount(x, minlength=48) + np.bincount(y, minlength=48)
        vainqueurs[num] = duel(x, y, pays)
        atteint[:, 1] += np.bincount(vainqueurs[num], minlength=48)
    for s, (_, tour) in enumerate(SUITE.items(), start=2):
        for num, a, b, pays in tour:
            vainqueurs[num] = duel(vainqueurs[a], vainqueurs[b], pays)
            atteint[:, s] += np.bincount(vainqueurs[num], minlength=48)
    res = pd.DataFrame(atteint / n, columns=STADES, index=pd.Index(EQUIPES, name="equipe"))
    return res.sort_values("titre", ascending=False)
