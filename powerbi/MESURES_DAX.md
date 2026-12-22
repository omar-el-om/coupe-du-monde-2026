# Mesures DAX

Dans **Modélisation > Nouvelle mesure**, coller une mesure à la fois. Si Power BI refuse les virgules, c'est qu'il est réglé sur les séparateurs régionaux : remplacer `,` par `;`.

```DAX
Probabilité du stade = AVERAGE ( fait_stade[probabilite] )
```
```DAX
Probabilité de titre =
CALCULATE ( [Probabilité du stade], fait_stade[ordre_stade] = 6 )
```
```DAX
Favori =
CALCULATE ( SELECTEDVALUE ( dim_equipe[equipe] ), TOPN ( 1, ALL ( dim_equipe ), dim_equipe[rang_prevu], ASC ) )
```
```DAX
Probabilité du favori =
MAXX ( ALL ( dim_equipe[equipe] ), [Probabilité de titre] )
```
```DAX
Champion réel =
CALCULATE ( SELECTEDVALUE ( dim_equipe[equipe] ), ALL ( dim_equipe ), dim_equipe[niveau_reel] = 6 )
```
```DAX
Rang prévu du champion =
CALCULATE ( MIN ( dim_equipe[rang_prevu] ), ALL ( dim_equipe ), dim_equipe[niveau_reel] = 6 )
```
```DAX
Elo moyen = AVERAGE ( fait_elo[elo] )
```
```DAX
Matchs joués = COUNTROWS ( fait_match )
```
```DAX
Matchs bien prédits = SUM ( fait_match[correct] )
```
```DAX
Taux de réussite = DIVIDE ( [Matchs bien prédits], [Matchs joués] )
```
```DAX
Perte logarithmique = AVERAGE ( fait_match[perte_log] )
```
```DAX
Log loss du modèle = AVERAGE ( fait_modele[log_loss] )
```

Format : pourcentage à une décimale pour les probabilités et l'exactitude, trois décimales pour les pertes.
