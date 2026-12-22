"""Modèles de match : Poisson (buts) et logistique (résultat), et mesures d'erreur."""
import numpy as np
from scipy.stats import poisson
from sklearn.linear_model import LogisticRegression, PoissonRegressor
from donnees import resultat

MAX_BUTS = 12


class ModelePoisson:
    """Buts attendus d'une équipe = exp(a + b * écart Elo + c * domicile + d * extérieur)."""

    def fit(self, m):
        ecart = (m["elo_home"] - m["elo_away"]).to_numpy() / 100
        dom = (~m["neutral"].astype(bool)).to_numpy().astype(float)
        zero = np.zeros_like(dom)
        X = np.vstack([np.c_[ecart, dom, zero], np.c_[-ecart, zero, dom]])
        y = np.r_[m["home_score"], m["away_score"]]
        self.reg = PoissonRegressor(alpha=0, max_iter=1000).fit(X, y)
        return self

    def buts_attendus(self, elo1, elo2, dom1=0, dom2=0):
        elo1, elo2, dom1, dom2 = np.broadcast_arrays(*map(np.asarray, (elo1, elo2, dom1, dom2)))
        a, (b, c, d) = self.reg.intercept_, self.reg.coef_
        x = (elo1 - elo2) / 100
        return np.exp(a + b * x + c * dom1 + d * dom2), np.exp(a - b * x + c * dom2 + d * dom1)

    def probas(self, elo1, elo2, dom1=0, dom2=0):
        """Probabilités (victoire 1, nul, victoire 2)."""
        l1, l2 = map(np.atleast_1d, self.buts_attendus(elo1, elo2, dom1, dom2))
        k = np.arange(MAX_BUTS + 1)
        grille = poisson.pmf(k[None], l1[:, None])[:, :, None] * poisson.pmf(k[None], l2[:, None])[:, None, :]
        p = np.c_[np.tril(grille, -1).sum((1, 2)), np.trace(grille, axis1=1, axis2=2),
                  np.triu(grille, 1).sum((1, 2))]
        return p / p.sum(1, keepdims=True)


class ModeleLogistique:
    """Régression logistique à 3 issues sur l'écart Elo et le domicile."""

    @staticmethod
    def _x(elo1, elo2, dom1, dom2):
        elo1, elo2, dom1, dom2 = np.broadcast_arrays(*map(np.atleast_1d, (elo1, elo2, dom1, dom2)))
        return np.c_[(elo1 - elo2) / 100, dom1.astype(float) - dom2]

    def fit(self, m):
        dom = (~m["neutral"].astype(bool)).to_numpy().astype(float)
        X = self._x(m["elo_home"].to_numpy(), m["elo_away"].to_numpy(), dom, np.zeros_like(dom))
        self.reg = LogisticRegression(C=1e6, max_iter=2000).fit(X, resultat(m["home_score"], m["away_score"]))
        return self

    def probas(self, elo1, elo2, dom1=0, dom2=0):
        return self.reg.predict_proba(self._x(elo1, elo2, dom1, dom2))


class ModeleReference:
    """Référence naïve : la fréquence historique de chaque issue sur terrain neutre."""

    def fit(self, m):
        n = m[m["neutral"].astype(bool)]
        f = np.bincount(resultat(n["home_score"], n["away_score"]), minlength=3) / len(n)
        cote = (f[0] + f[2]) / 2
        self.p = np.array([cote, f[1], cote])
        return self

    def probas(self, elo1, elo2, dom1=0, dom2=0):
        return np.tile(self.p, (len(np.atleast_1d(elo1)), 1))


def log_loss_par_match(p, y):
    return -np.log(p[np.arange(len(y)), y])


def rps_par_match(p, y):
    """Ranked Probability Score : tient compte de l'ordre victoire / nul / défaite."""
    reel = np.eye(3)[y]
    return ((p.cumsum(1) - reel.cumsum(1))[:, :2] ** 2).sum(1) / 2


def evaluer(p, y):
    y = np.asarray(y)
    return {"exactitude": (p.argmax(1) == y).mean(), "log_loss": log_loss_par_match(p, y).mean(),
            "rps": rps_par_match(p, y).mean()}
