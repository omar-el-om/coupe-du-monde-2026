"""Graphiques du rapport : python src/graphiques.py (après pipeline.py)"""
import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
import config as C

ENCRE, GRIS, GRILLE = "#191919", "#666666", "#e6e6e6"
BLEU, ORANGE, AQUA, JAUNE = "#257de0", "#f47230", "#00b894", "#f2a600"
CLAIR = "#b6d5f8"
RAMPE = LinearSegmentedColormap.from_list("bleus", ["#ffffff", "#cce3fd", "#84b9f3", "#257de0", "#0e3d7e"])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": ENCRE, "axes.labelcolor": GRIS,
                     "xtick.color": GRIS, "ytick.color": ENCRE, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.edgecolor": GRILLE, "figure.dpi": 110, "savefig.dpi": 160,
                     "axes.titleweight": "bold", "axes.titlesize": 13, "axes.titlelocation": "left"})


def pct(x):
    return f"{100 * x:.1f} %".replace(".", ",")


def lire(nom, **k):
    return pd.read_csv(C.PROCESSED / nom, **k)


def favoris():
    d = lire("probabilites_2026.csv").head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(d["nom"], d["titre"], height=.62, color=[BLEU if n == "Espagne" else CLAIR for n in d["nom"]])
    for i, v in enumerate(d["titre"]):
        ax.text(v + .003, i, pct(v), va="center")
    ax.set_title("L'Espagne était favorite avant le tournoi, avec 1 chance sur 4", pad=24)
    ax.text(0, 1.02, "Probabilité de titre, données arrêtées au 31 mars 2026, 10 000 simulations",
            transform=ax.transAxes, color=GRIS)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(length=0)
    return fig


def parcours():
    d = lire("probabilites_2026.csv").head(16)
    v = d[C.STADES].to_numpy()
    fig, ax = plt.subplots(figsize=(8, 7))
    ax.imshow(v, cmap=RAMPE, vmin=0, vmax=1, aspect="auto")
    for i in range(v.shape[0]):
        for j in range(v.shape[1]):
            ax.text(j, i, f"{100 * v[i, j]:.0f} %", ha="center", va="center",
                    color="white" if v[i, j] > .62 else ENCRE,
                    fontweight="bold" if d["niveau_reel"].iloc[i] > j else "normal")
            if d["niveau_reel"].iloc[i] > j:
                ax.add_patch(plt.Rectangle((j - .45, i - .43), .9, .86, fill=False, ec=ORANGE, lw=1.8))
    ax.set_xticks(range(6), [s.capitalize() for s in C.STADES])
    ax.set_yticks(range(16), d["nom"])
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("Les quatre favoris du modèle ont atteint les demi-finales", pad=46)
    ax.text(0, 1.075, "Probabilité d'atteindre chaque stade. Cadre orange : stade réellement atteint",
            transform=ax.transAxes, color=GRIS)
    return fig


def evolution_elo():
    d = lire("historique_elo.csv", parse_dates=["mois"])
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    fins = {}
    for e, c in zip(["Espagne", "Argentine", "France", "Angleterre"], [BLEU, ORANGE, AQUA, JAUNE]):
        s = d[d["equipe"] == e]
        ax.plot(s["mois"], s["elo"], color=c, lw=2, label=e)
        fins[e] = (s["mois"].iloc[-1], s["elo"].iloc[-1])
    for e, (x, y) in fins.items():
        ax.annotate(e, (x, y), xytext=(7, 0), textcoords="offset points", va="center")
    ax.grid(axis="y", color=GRILLE, lw=.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.margins(x=.02)
    ax.legend(frameon=False, ncols=4, loc="upper left", fontsize=9)
    ax.set_ylim(1900, 2290)
    ax.set_title("L'Espagne a pris la première place du classement Elo", pad=24)
    ax.text(0, 1.03, "Classement Elo avant match, janvier 2018 à mars 2026", transform=ax.transAxes, color=GRIS)
    return fig


def comparaison_modeles():
    b = lire("backtest.csv").rename(columns={"mondial": "annee"})
    e = lire("evaluation_2026.csv").assign(annee=2026)
    d = pd.concat([b, e]).pivot(index="annee", columns="modele", values="log_loss")
    fig, ax = plt.subplots(figsize=(8, 4.4))
    for k, (nom, c, mk) in enumerate([("Référence naïve", GRIS, "s"), ("Logistique", ORANGE, "D"), ("Poisson", BLEU, "o")]):
        ax.scatter([a + .13 * (k - 1) for a in range(5)], d[nom], color=c, marker=mk, s=70, label=nom, zorder=3, edgecolor="white")
    ax.set_xticks(range(5), [str(a) for a in d.index])
    ax.grid(axis="y", color=GRILLE, lw=.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.set_xlim(-.4, 4.4)
    ax.legend(frameon=False, ncols=3, loc="lower left")
    ax.set_ylim(.75, 1.15)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.2f}".replace(".", ","))
    ax.set_title("Les modèles font mieux que la référence sur les cinq Mondiaux", pad=24)
    ax.text(0, 1.03, "Log loss par Mondial : plus c'est bas, meilleure est la prédiction", transform=ax.transAxes, color=GRIS)
    return fig


FIGURES = {"01_favoris": favoris, "02_parcours": parcours, "03_evolution_elo": evolution_elo,
           "04_comparaison_modeles": comparaison_modeles}

if __name__ == "__main__":
    matplotlib.use("Agg")
    C.FIGURES.mkdir(parents=True, exist_ok=True)
    for nom, f in FIGURES.items():
        fig = f()
        fig.savefig(C.FIGURES / f"{nom}.png", bbox_inches="tight", facecolor="white")
        plt.close(fig)
