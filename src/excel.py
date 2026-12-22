"""Construit le classeur d'exploration Excel et la source de données Power BI."""
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import DataBarRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.table import Table, TableStyleInfo
import config as C
from donnees import charger_matchs, controle_qualite

POLICE = "Arial"
ENTETE = PatternFill("solid", fgColor="0F4A96")
SAISIE = PatternFill("solid", fgColor="FFFF00")
DEBUT_EXCEL = "2022-01-01"


def titre(ws, texte, sous=None):
    ws["A1"] = texte
    ws["A1"].font = Font(name=POLICE, size=16, bold=True, color="0F4A96")
    if sous:
        ws["A2"] = sous
        ws["A2"].font = Font(name=POLICE, italic=True, color="666666")
    ws.sheet_view.showGridLines = False


def entetes(ws, ligne, noms, col=1):
    for j, n in enumerate(noms, col):
        c = ws.cell(ligne, j, n)
        c.font = Font(name=POLICE, bold=True, color="FFFFFF")
        c.fill = ENTETE
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def largeurs(ws, tailles):
    for j, t in enumerate(tailles, 1):
        ws.column_dimensions[get_column_letter(j)].width = t


def finir(wb, chemin):
    for ws in wb:
        ws.page_setup.orientation, ws.page_setup.fitToHeight = "landscape", 0
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        for ligne in ws.iter_rows():
            for c in ligne:
                if c.value is not None and c.font.name != POLICE:
                    c.font = Font(name=POLICE, size=10)
    wb.save(chemin)


def classeur_exploration():
    tous = charger_matchs()
    eq = pd.read_csv(C.PROCESSED / "probabilites_2026.csv")
    m = tous[(tous["date"] >= DEBUT_EXCEL) & (tous["date"] <= C.DATE_COUPURE)
             & (tous["home_team"].isin(eq["equipe"]) | tous["away_team"].isin(eq["equipe"]))]
    fr = lambda s: s.map(lambda e: C.NOMS_FR.get(e, e))
    wb = Workbook()

    # --- Lisez-moi ---
    ws = wb.active
    ws.title = "Lisez-moi"
    titre(ws, "Coupe du monde 2026 : exploration des équipes qualifiées")
    lignes = [
        ("Objectif", "Explorer les résultats des 48 qualifiés avant de construire le modèle de prédiction."),
        ("Période", f"Matchs du 1er janvier 2022 au 31 mars 2026 ({len(m)} matchs avec au moins un qualifié)."),
        ("Source", "github.com/martj42/international_results, licence CC0."),
        ("Matchs", "Données nettoyées, une ligne par match. La colonne H est une formule."),
        ("Équipes", "Bilan de chaque équipe, calculé par formules. Modifiez la cellule jaune pour changer la date de départ."),
        ("Comparateur", "Choisissez deux équipes dans les cellules jaunes pour les comparer."),
        ("Prévisions", "Probabilités calculées en Python (10 000 simulations), collées ici en valeurs."),
        ("Contrôles", "Vérifications de qualité et contrôles de cohérence des formules."),
        ("Limite", "Les scores incluent la prolongation, pas les tirs au but : un match gagné aux tirs au but compte comme un nul."),
        ("Limite", "Le bilan ne tient pas compte de la force des adversaires. C'est le rôle du classement Elo."),
        ("Noms", "Les 48 qualifiés sont en français. Les autres équipes gardent le nom de la source."),
    ]
    for i, (a, b) in enumerate(lignes, 3):
        ws.cell(i, 1, a).font = Font(name=POLICE, bold=True)
        ws.cell(i, 2, b).alignment = Alignment(wrap_text=True, vertical="top")
    largeurs(ws, [16, 105])

    # --- Matchs ---
    wd = wb.create_sheet("Matchs")
    noms = ["Date", "Équipe 1", "Équipe 2", "Buts 1", "Buts 2", "Compétition", "Terrain neutre", "Résultat"]
    entetes(wd, 1, noms)
    for i, r in enumerate(m.itertuples(index=False), 2):
        vals = [r.date.to_pydatetime(), C.NOMS_FR.get(r.home_team, r.home_team), C.NOMS_FR.get(r.away_team, r.away_team),
                int(r.home_score), int(r.away_score), r.tournament, "Oui" if r.neutral else "Non",
                f'=IF(D{i}>E{i},"1",IF(D{i}=E{i},"N","2"))']
        for j, v in enumerate(vals, 1):
            wd.cell(i, j, v)
        wd.cell(i, 1).number_format = "dd/mm/yyyy"
    n = len(m) + 1
    t = Table(displayName="tMatchs", ref=f"A1:H{n}")
    t.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    wd.add_table(t)
    wd.freeze_panes = "A2"
    largeurs(wd, [12, 22, 22, 9, 9, 36, 15, 10])

    # --- Équipes ---
    we = wb.create_sheet("Équipes")
    titre(we, "Bilan des 48 qualifiés avant le Mondial")
    we["A2"], we["B2"] = "Depuis le", pd.Timestamp(DEBUT_EXCEL).to_pydatetime()
    we["B2"].number_format = "dd/mm/yyyy"
    we["B2"].fill = SAISIE
    we["B2"].font = Font(name=POLICE, color="0000FF")
    we["C2"] = "Cellule jaune modifiable. Données disponibles à partir du 01/01/2022."
    entetes(we, 4, ["Équipe", "Groupe", "Matchs", "Victoires", "Nuls", "Défaites", "Buts pour", "Buts contre",
                    "Différence", "% victoires", "Buts pour / match", "Buts contre / match", "Elo (31/03/2026)"])
    dt, a, b, x, y, res = (f"Matchs!${k}$2:${k}${n}" for k in "ABCDEH")
    for i, r in enumerate(eq.sort_values("nom", key=lambda s: s.str.normalize("NFD")).itertuples(), 5):
        d = f'{dt},">="&$B$2'
        we.cell(i, 1, r.nom)
        we.cell(i, 2, r.groupe)
        we.cell(i, 3, f"=COUNTIFS({a},$A{i},{d})+COUNTIFS({b},$A{i},{d})")
        we.cell(i, 4, f'=COUNTIFS({a},$A{i},{res},"1",{d})+COUNTIFS({b},$A{i},{res},"2",{d})')
        we.cell(i, 5, f'=COUNTIFS({a},$A{i},{res},"N",{d})+COUNTIFS({b},$A{i},{res},"N",{d})')
        we.cell(i, 6, f"=C{i}-D{i}-E{i}")
        we.cell(i, 7, f"=SUMIFS({x},{a},$A{i},{d})+SUMIFS({y},{b},$A{i},{d})")
        we.cell(i, 8, f"=SUMIFS({y},{a},$A{i},{d})+SUMIFS({x},{b},$A{i},{d})")
        we.cell(i, 9, f"=G{i}-H{i}")
        we.cell(i, 10, f"=IF(C{i}=0,0,D{i}/C{i})").number_format = "0.0%"
        we.cell(i, 11, f"=IF(C{i}=0,0,G{i}/C{i})").number_format = "0.00"
        we.cell(i, 12, f"=IF(C{i}=0,0,H{i}/C{i})").number_format = "0.00"
        we.cell(i, 13, round(r.elo)).font = Font(name=POLICE, size=10, color="0000FF")
    we.auto_filter.ref = "A4:M52"
    we.freeze_panes = "B5"
    we.row_dimensions[4].height = 32
    we.conditional_formatting.add("J5:J52", DataBarRule("num", 0, "num", 1, color="84B9F3"))
    largeurs(we, [22, 12, 10, 10, 8, 10, 10, 11, 12, 13, 13, 13, 14])

    # --- Comparateur ---
    wc = wb.create_sheet("Comparateur")
    titre(wc, "Comparateur d'équipes", "Choisissez deux équipes dans les cellules jaunes.")
    entetes(wc, 4, ["Indicateur", "Équipe 1", "Équipe 2"])
    wc["A5"], wc["B5"], wc["C5"] = "Équipe", "Espagne", "Argentine"
    dv = DataValidation(type="list", formula1="='Équipes'!$A$5:$A$52", allow_blank=False)
    wc.add_data_validation(dv)
    dv.add("B5:C5")
    for c in ("B5", "C5"):
        wc[c].fill = SAISIE
        wc[c].font = Font(name=POLICE, bold=True, color="0000FF")
    inds = [("Matchs", "C", "0"), ("Victoires", "D", "0"), ("% victoires", "J", "0.0%"), ("Buts pour / match", "K", "0.00"),
            ("Buts contre / match", "L", "0.00"), ("Elo", "M", "0")]
    for i, (nom, col, f) in enumerate(inds, 6):
        wc.cell(i, 1, nom)
        for j in (2, 3):
            L = get_column_letter(j)
            wc.cell(i, j, f"=INDEX('Équipes'!${col}$5:${col}$52,MATCH({L}$5,'Équipes'!$A$5:$A$52,0))").number_format = f
    k = 6 + len(inds)
    wc.cell(k, 1, "Probabilité de titre 2026")
    for j in (2, 3):
        L = get_column_letter(j)
        wc.cell(k, j, f"=INDEX('Prévisions'!$H$5:$H$52,MATCH({L}$5,'Prévisions'!$B$5:$B$52,0))").number_format = "0.0%"
    wc.cell(k + 1, 1, "Score attendu (formule Elo, terrain neutre)")
    wc.cell(k + 1, 2, "=1/(1+10^((C11-B11)/400))").number_format = "0.0%"
    wc.cell(k + 1, 3, f"=1-B{k + 1}").number_format = "0.0%"
    wc.cell(k + 2, 1, "Confrontations directes depuis 2022")
    wc.cell(k + 2, 2, f"=COUNTIFS({a},B5,{b},C5)+COUNTIFS({a},C5,{b},B5)")
    wc.cell(k + 4, 1, "La formule Elo donne un score attendu : un nul compte pour une demi-victoire.")
    for i in range(6, k + 3):
        for j in (2, 3):
            wc.cell(i, j).alignment = Alignment(horizontal="center")
    largeurs(wc, [50, 20, 20])

    # --- Prévisions ---
    wp = wb.create_sheet("Prévisions")
    titre(wp, "Probabilités par équipe avant le Mondial",
          "Valeurs issues de src/pipeline.py : 10 000 simulations, données arrêtées au 31 mars 2026.")
    entetes(wp, 4, ["Rang", "Équipe", *[s.capitalize() for s in C.STADES], "Stade réellement atteint"])
    reel = ["Groupes", "Seizièmes", "Huitièmes", "Quarts", "Demies", "Finale", "Titre"]
    for i, r in enumerate(eq.itertuples(), 5):
        wp.cell(i, 1, r.rang_prevu)
        wp.cell(i, 2, r.nom)
        for j, s in enumerate(C.STADES, 3):
            wp.cell(i, j, float(eq.loc[i - 5, s])).number_format = "0.0%"
        wp.cell(i, 9, reel[r.niveau_reel])
    wp.cell(53, 2, "Total")
    for j in range(3, 9):
        L = get_column_letter(j)
        wp.cell(53, j, f"=SUM({L}5:{L}52)").number_format = "0.00"
    for L in "CDEFGH":
        wp.conditional_formatting.add(f"{L}5:{L}52", DataBarRule("num", 0, "num", 1, color="84B9F3"))
    wp.freeze_panes = "C5"
    largeurs(wp, [8, 22, 12, 12, 12, 12, 12, 12, 24])
    ch = BarChart()
    ch.type, ch.style, ch.title = "bar", 10, "Probabilité de titre : les 10 favoris"
    ch.add_data(Reference(wp, min_col=8, min_row=5, max_row=14))
    ch.set_categories(Reference(wp, min_col=2, min_row=5, max_row=14))
    ch.legend, ch.gapWidth, ch.height, ch.width = None, 50, 9, 17
    ch.x_axis.scaling.orientation = "maxMin"
    ch.y_axis.number_format, ch.y_axis.majorGridlines = "0%", None
    ch.x_axis.delete = ch.y_axis.delete = False
    ch.roundedCorners, ch.title.overlay = False, False
    ch.series[0].graphicalProperties.solidFill = "257DE0"
    wp.add_chart(ch, "K4")

    # --- Contrôles ---
    wq = wb.create_sheet("Contrôles")
    titre(wq, "Contrôles de qualité", "Partie 1 : base complète (Python). Partie 2 : cohérence des formules de ce classeur.")
    entetes(wq, 4, ["Contrôle", "Valeur"])
    for i, (k1, v) in enumerate(controle_qualite(tous).items(), 5):
        wq.cell(i, 1, k1.capitalize())
        wq.cell(i, 2, v)
    r0 = 15
    entetes(wq, r0, ["Contrôle", "Valeur", "Attendu", "Statut"])
    tests = [("Lignes de la feuille Matchs", f"=COUNT({dt})", len(m)),
             ("Champions simulés (somme des probabilités)", "=ROUND('Prévisions'!H53,6)", 1),
             ("Équipes en seizièmes (somme)", "=ROUND('Prévisions'!C53,6)", 32),
             ("Équipes qualifiées", "=COUNTA('Équipes'!A5:A52)", 48),
             ("Matchs = victoires + nuls + défaites", "=SUM('Équipes'!C5:C52)-SUM('Équipes'!D5:F52)", 0),
             ("Équipes avec un nombre de défaites négatif", "=COUNTIF('Équipes'!F5:F52,\"<0\")", 0)]
    for i, (nom, f, att) in enumerate(tests, r0 + 1):
        wq.cell(i, 1, nom)
        wq.cell(i, 2, f)
        wq.cell(i, 3, att)
        wq.cell(i, 4, f'=IF(B{i}=C{i},"OK","À vérifier")')
    largeurs(wq, [50, 16, 12, 14])
    finir(wb, C.RACINE / "excel" / "exploration_coupe_du_monde.xlsx")


def source_powerbi():
    """Un classeur typé : pas de problème de virgule décimale à l'import en français."""
    eq = pd.read_csv(C.PROCESSED / "probabilites_2026.csv")
    reel = ["Groupes", "Seizièmes", "Huitièmes", "Quarts", "Demies", "Finale", "Titre"]
    dim = eq[["nom", "groupe", "elo", "rang_prevu", "niveau_reel"]].rename(columns={"nom": "equipe"})
    dim["elo"] = dim["elo"].round(1)
    dim["stade_reel"] = dim["niveau_reel"].map(lambda k: reel[k])
    st = eq.melt(id_vars=["nom", "niveau_reel"], value_vars=C.STADES, var_name="stade", value_name="probabilite")
    st["ordre_stade"] = st["stade"].map({s: i for i, s in enumerate(C.STADES, 1)})
    st["atteint"] = (st["niveau_reel"] >= st["ordre_stade"]).astype(int)
    st["stade"] = st["stade"].str.capitalize()
    st = st.rename(columns={"nom": "equipe"}).drop(columns="niveau_reel")
    ma = pd.read_csv(C.PROCESSED / "predictions_matchs_2026.csv", parse_dates=["date"])
    ma.insert(0, "id_match", range(1, len(ma) + 1))
    ma["affiche"] = ma["equipe_1"] + " - " + ma["equipe_2"]
    ma["score_reel"] = ma["buts_reels_1"].astype(str) + " - " + ma["buts_reels_2"].astype(str)
    ma["perte_log"] = -np.log(ma["proba_issue_reelle"])
    lien = pd.concat([ma[["id_match", f"equipe_{k}"]].set_axis(["id_match", "equipe"], axis=1) for k in (1, 2)])
    el = pd.read_csv(C.PROCESSED / "historique_elo.csv", parse_dates=["mois"])
    bt = pd.read_csv(C.PROCESSED / "backtest.csv")
    ev = pd.read_csv(C.PROCESSED / "evaluation_2026.csv").assign(mondial=2026)
    mo = pd.concat([bt, ev])[bt.columns]
    wb = Workbook()
    wb.remove(wb.active)
    for nom, d in {"dim_equipe": dim, "fait_stade": st, "fait_match": ma, "lien_match_equipe": lien,
                   "fait_elo": el, "fait_modele": mo}.items():
        ws = wb.create_sheet(nom)
        ws.append(list(d.columns))
        for r in d.itertuples(index=False):
            ws.append([v.to_pydatetime() if isinstance(v, pd.Timestamp) else v.item() if hasattr(v, "item") else v for v in r])
        for ligne in ws.iter_rows(min_row=2):
            for c in ligne:
                if hasattr(c.value, "year"):
                    c.number_format = "dd/mm/yyyy"
        t = Table(displayName=nom, ref=f"A1:{get_column_letter(d.shape[1])}{len(d) + 1}")
        t.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
        ws.add_table(t)
        largeurs(ws, [18] * d.shape[1])
    finir(wb, C.RACINE / "powerbi" / "donnees_powerbi.xlsx")


if __name__ == "__main__":
    classeur_exploration()
    source_powerbi()
