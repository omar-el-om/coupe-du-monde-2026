"""Paramètres du projet, réunis en un seul endroit."""
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
RAW = RACINE / "data" / "raw"
PROCESSED = RACINE / "data" / "processed"
FIGURES = RACINE / "reports" / "figures"

# Dernier jour de données visible par le modèle. Au 31 mars 2026, les 48
# qualifiés sont connus et aucun match du Mondial n'a été joué.
DATE_COUPURE = "2026-03-31"
DEBUT_MONDIAL = "2026-06-11"
DEBUT_APPRENTISSAGE = "2002-01-01"
N_SIMULATIONS = 10_000
GRAINE = 2026

# Dates de début des Mondiaux utilisés pour choisir le modèle.
MONDIAUX_TEST = {2010: "2010-06-11", 2014: "2014-06-12", 2018: "2018-06-14", 2022: "2022-11-20"}

# Classement Elo
ELO_INITIAL = 1500
AVANTAGE_DOMICILE = 100

GROUPES = {
    "A": ["Mexico", "South Africa", "South Korea", "Czech Republic"],
    "B": ["Canada", "Bosnia and Herzegovina", "Qatar", "Switzerland"],
    "C": ["Brazil", "Morocco", "Haiti", "Scotland"],
    "D": ["United States", "Paraguay", "Australia", "Turkey"],
    "E": ["Germany", "Curaçao", "Ivory Coast", "Ecuador"],
    "F": ["Netherlands", "Japan", "Sweden", "Tunisia"],
    "G": ["Belgium", "Egypt", "Iran", "New Zealand"],
    "H": ["Spain", "Cape Verde", "Saudi Arabia", "Uruguay"],
    "I": ["France", "Senegal", "Iraq", "Norway"],
    "J": ["Argentina", "Algeria", "Austria", "Jordan"],
    "K": ["Portugal", "DR Congo", "Uzbekistan", "Colombia"],
    "L": ["England", "Croatia", "Ghana", "Panama"],
}

# Seizièmes de finale : (n° de match, équipe 1, équipe 2, pays hôte du match).
# "1E" = premier du groupe E ; "3:ABCDF" = un troisième venant de ces groupes.
SEIZIEMES = [
    (73, "2A", "2B", "United States"), (74, "1E", "3:ABCDF", "United States"),
    (75, "1F", "2C", "Mexico"), (76, "1C", "2F", "United States"),
    (77, "1I", "3:CDFGH", "United States"), (78, "2E", "2I", "United States"),
    (79, "1A", "3:CEFHI", "Mexico"), (80, "1L", "3:EHIJK", "United States"),
    (81, "1D", "3:BEFIJ", "United States"), (82, "1G", "3:AEHIJ", "United States"),
    (83, "2K", "2L", "Canada"), (84, "1H", "2J", "United States"),
    (85, "1B", "3:EFGIJ", "Canada"), (86, "1J", "2H", "United States"),
    (87, "1K", "3:DEIJL", "United States"), (88, "2D", "2G", "United States"),
]
# Suite du tableau : (n° de match, vainqueur de, vainqueur de, pays hôte).
SUITE = {
    "quarts": [(89, 74, 77, "United States"), (90, 73, 75, "United States"),
               (91, 76, 78, "United States"), (92, 79, 80, "Mexico"),
               (93, 83, 84, "United States"), (94, 81, 82, "United States"),
               (95, 86, 88, "United States"), (96, 85, 87, "Canada")],
    "demies": [(97, 89, 90, "United States"), (98, 93, 94, "United States"),
               (99, 91, 92, "United States"), (100, 95, 96, "United States")],
    "finale": [(101, 97, 98, "United States"), (102, 99, 100, "United States")],
    "titre": [(104, 101, 102, "United States")],
}
STADES = ["seizièmes", "huitièmes", "quarts", "demies", "finale", "titre"]

NOMS_FR = {
    "Mexico": "Mexique", "South Africa": "Afrique du Sud", "South Korea": "Corée du Sud",
    "Czech Republic": "Tchéquie", "Canada": "Canada", "Bosnia and Herzegovina": "Bosnie-Herzégovine",
    "Qatar": "Qatar", "Switzerland": "Suisse", "Brazil": "Brésil", "Morocco": "Maroc", "Haiti": "Haïti",
    "Scotland": "Écosse", "United States": "États-Unis", "Paraguay": "Paraguay", "Australia": "Australie",
    "Turkey": "Turquie", "Germany": "Allemagne", "Curaçao": "Curaçao", "Ivory Coast": "Côte d'Ivoire",
    "Ecuador": "Équateur", "Netherlands": "Pays-Bas", "Japan": "Japon", "Sweden": "Suède",
    "Tunisia": "Tunisie", "Belgium": "Belgique", "Egypt": "Égypte", "Iran": "Iran",
    "New Zealand": "Nouvelle-Zélande", "Spain": "Espagne", "Cape Verde": "Cap-Vert",
    "Saudi Arabia": "Arabie saoudite", "Uruguay": "Uruguay", "France": "France", "Senegal": "Sénégal",
    "Iraq": "Irak", "Norway": "Norvège", "Argentina": "Argentine", "Algeria": "Algérie",
    "Austria": "Autriche", "Jordan": "Jordanie", "Portugal": "Portugal", "DR Congo": "RD Congo",
    "Uzbekistan": "Ouzbékistan", "Colombia": "Colombie", "England": "Angleterre", "Croatia": "Croatie",
    "Ghana": "Ghana", "Panama": "Panama",
}
