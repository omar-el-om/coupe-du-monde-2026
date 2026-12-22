import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import config as C
from donnees import charger_matchs, resultat
from elo import calculer_elo, facteur_buts, score_attendu
from modele import ModelePoisson, rps_par_match
from pipeline import matchs_du_mondial, predire, preparer
from tournoi import EQUIPES, TABLE_TROISIEMES, simuler


@pytest.fixture(scope="module")
def matchs():
    return charger_matchs()


@pytest.fixture(scope="module")
def prepare(matchs):
    train, elo = preparer(matchs, C.DATE_COUPURE, inclus=True)
    return ModelePoisson().fit(train), elo


def test_elo_formules():
    assert score_attendu(0) == 0.5
    assert score_attendu(400) == pytest.approx(10 / 11)
    assert [facteur_buts(k) for k in (0, 1, 2, 3)] == [1, 1, 1.5, 1.75]


def test_elo_somme_constante(matchs):
    _, elo = calculer_elo(matchs.head(5000))
    assert np.mean(list(elo.values())) == pytest.approx(C.ELO_INITIAL)


def test_aucune_fuite(matchs):
    """Falsifier tous les matchs après la coupure ne doit rien changer."""
    faux = matchs.copy()
    apres = faux["date"] > C.DATE_COUPURE
    faux.loc[apres, "home_score"] = 99
    t1, e1 = preparer(matchs, C.DATE_COUPURE, inclus=True)
    t2, e2 = preparer(faux, C.DATE_COUPURE, inclus=True)
    assert apres.sum() > 100 and e1 == e2 and t1.equals(t2)


def test_probabilites(prepare):
    m, _ = prepare
    p = m.probas(np.array([2000, 1800]), np.array([1800, 2000]))
    assert np.allclose(p.sum(1), 1)
    assert np.allclose(p[0], p[1][::-1])  # symétrie sur terrain neutre
    assert p[0, 0] > p[0, 2]


def test_rps():
    p = np.array([[1.0, 0, 0], [0, 0, 1.0]])
    assert rps_par_match(p, np.array([0, 0])).tolist() == [0, 1]


def test_groupes_conformes_au_reel(matchs):
    g = matchs_du_mondial(matchs, 2026)
    g = g[g["date"] < "2026-06-28"]
    groupe = {e: k for k, l in C.GROUPES.items() for e in l}
    assert len(g) == 72 and len(set(EQUIPES)) == 48
    assert (g["home_team"].map(groupe) == g["away_team"].map(groupe)).all()


def test_troisiemes():
    permis = {n: b[2:] for n, _, b, _ in C.SEIZIEMES if b.startswith("3:")}
    assert len(TABLE_TROISIEMES) == 495
    for combi, a in TABLE_TROISIEMES.items():
        assert sorted(a.values()) == sorted(combi)
        assert all(g in permis[n] for n, g in a.items())


def test_simulation(prepare):
    m, elo = prepare
    r = simuler(elo, m, 500, 1)
    assert np.allclose(r.sum(), [32, 16, 8, 4, 2, 1])
    assert (r.diff(axis=1).iloc[:, 1:] <= 1e-12).all().all()
    assert r.equals(simuler(elo, m, 500, 1))


def test_simulation_equilibree(prepare):
    """À forces égales, personne ne doit être nettement favorisé par le code."""
    m, _ = prepare
    r = simuler(dict.fromkeys(EQUIPES, 1800), m, 10_000, 3)["titre"]
    neutres = r.drop(["Mexico", "Canada", "United States"])
    assert neutres.max() < 0.035 and neutres.min() > 0.01


def test_resultat():
    assert resultat(pd.Series([2, 1, 0]), pd.Series([0, 1, 3])).tolist() == [0, 1, 2]
