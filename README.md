# ⚽ Coupe du monde 2026 : prédire le vainqueur avec les données d'avant le tournoi

**Un modèle limité aux matchs joués jusqu'au 31 mars 2026 aurait-il vu venir le champion ?**

`Python` · `Excel` · `Power BI` · `Statistiques` · `Simulation Monte-Carlo`

![Probabilité de titre des 12 favoris](reports/figures/01_favoris.png)

## L'essentiel

| | Avant le tournoi (modèle) | Résultat réel |
|---|---|---|
| Vainqueur | **Espagne, 25,0 %** | **Espagne** |
| Finale | Espagne et Argentine, les deux premiers favoris | Espagne 1 - 0 Argentine (a.p.) |
| Demi-finalistes | Espagne, Argentine, France, Angleterre | Espagne, Argentine, France, Angleterre |
| Issue des 104 matchs | **67,3 % bien prédites** (référence naïve : 47,1 %) | |

**À lire avec prudence :** à 25 %, le favori perd trois fois sur quatre. Trouver les quatre demi-finalistes tient aussi à la chance. La preuve la plus solide est ailleurs : le modèle bat la référence sur les cinq Mondiaux testés, de 2010 à 2026.

> **Transparence :** ce projet est un *backtest*. Il a été réalisé après la compétition, avec des données volontairement coupées au 31 mars 2026. Un test automatique vérifie qu'aucun match postérieur n'influence les prédictions.

## Le tableau de bord Power BI

![Tableau de bord Power BI : Coupe du monde 2026](reports/figures/tableau_de_bord.png)

Fichier à télécharger : [`Coupe_du_monde_2026.pbix`](powerbi/Coupe_du_monde_2026.pbix). Les mesures sont expliquées dans [`MESURES_DAX.md`](powerbi/MESURES_DAX.md).

## Démarche

1. **Contrôle des données** : 47 520 matchs retenus depuis 1872, aucune valeur manquante.
2. **Force des équipes** : classement Elo recalculé match par match.
3. **Modèle de match** : régression de Poisson sur les buts, selon l'écart Elo et le terrain.
4. **Validation** : test sur les Mondiaux 2010, 2014, 2018 et 2022, face à deux autres modèles.
5. **Simulation** : le Mondial 2026 joué 10 000 fois, avec son format à 48 équipes.
6. **Confrontation** aux vrais résultats et test de sensibilité.

## Résultats

### Le parcours prévu et le parcours réel
![Probabilité d'atteindre chaque stade](reports/figures/02_parcours.png)

### La qualité des prédictions
![Comparaison des modèles](reports/figures/04_comparaison_modeles.png)

| Modèle | Log loss 2010-2022 | Log loss 2026 | Exactitude 2026 |
|---|---|---|---|
| Référence naïve | 1,071 | 1,074 | 47,1 % |
| Régression logistique | 0,983 | **0,841** | **68,3 %** |
| **Poisson (retenu)** | **0,980** | 0,857 | 67,3 % |

Poisson a été choisi sur 2010-2022, avant de regarder 2026. La logistique fait un peu mieux sur 2026, mais le choix n'a pas été changé après coup. Sur 2026, le gain de log loss de Poisson face à la référence est de 0,217 (intervalle de confiance à 95 % : 0,134 à 0,297).

### Là où le modèle s'est trompé
- **Les nuls :** il n'en désigne jamais comme issue la plus probable, alors qu'il y en a eu 24 sur 104.
- **Les surprises :** Espagne - Cap-Vert (0 - 0) n'avait que 6 % de chances de finir sur un nul.
- **Les outsiders :** 4 quarts-de-finalistes trouvés sur 8. Maroc, Suisse, Norvège et Belgique ont été sous-estimés.

### La conclusion est-elle solide ?
Avec trois dates de coupure et trois niveaux d'incertitude, l'Espagne reste favorite dans les neuf scénarios, avec 19,5 % à 26,1 % de chances.

## Contenu du dépôt

```
├── data/raw/            Données sources (CC0)
├── data/processed/      Résultats produits par le code
├── excel/               Classeur d'exploration avec formules et comparateur d'équipes
├── notebooks/           Analyse complète commentée
├── powerbi/             Tableau de bord, données, mesures DAX
├── reports/figures/     Graphiques
├── src/                 Code Python
└── tests/               10 tests automatiques
```

## Reproduire le projet

```bash
pip install -r requirements.txt
python src/pipeline.py      # calculs (moins d'une minute)
python src/graphiques.py    # graphiques
python src/excel.py         # classeur Excel et source Power BI
pytest                      # tests
```

La graine aléatoire est fixée : les chiffres ci-dessus se retrouvent à l'identique. Ouvrir une fois le classeur dans Excel après `excel.py` pour calculer les formules.

## Limites

- Les scores incluent la prolongation, mais pas les tirs au but.
- Ni les blessures, ni les compositions, ni la valeur des joueurs ne sont prises en compte.
- Les égalités de points en groupe sont départagées par la différence de buts, puis les buts marqués. Le règlement complet est plus détaillé.
- La place des meilleurs troisièmes respecte les groupes autorisés, mais pas la table exacte de la FIFA.
- Les tirs au but sont simulés à 50/50.

## Source

[International football results](https://github.com/martj42/international_results), Mart Jürisoo, licence CC0. Méthode Elo : [eloratings.net](https://www.eloratings.net/about).
