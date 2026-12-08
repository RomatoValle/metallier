"""Calculs métier : entraxes de barreaux et escaliers (formule de Blondel).

Toutes les dimensions sont en millimètres.
"""
from dataclasses import dataclass, field
import math


# --------------------------------------------------------------------------
# ENTRAXES
# --------------------------------------------------------------------------
@dataclass
class ResultatEntraxes:
    nb_barreaux: int
    vide: float            # vide entre deux barreaux
    vide_extremite: float  # vide entre le montant et le 1er / dernier barreau
    entraxe: float         # axe à axe entre deux barreaux
    positions: list = field(default_factory=list)  # axes depuis le début de la longueur
    depasse: bool = False  # vide supérieur au vide maxi (nombre imposé)


def calcul_entraxes(longueur, largeur_barreau, vide_max=110.0, nb_impose=None):
    """Répartit des barreaux sur une longueur libre (entre montants), avec des
    vides tous égaux (extrémités comprises).

    - nb_impose = None : nombre de barreaux mini pour respecter vide_max.
    - nb_impose = n : on pose n barreaux, même si le vide dépasse vide_max
      (l'attribut depasse l'indique).
    """
    L, b, v = float(longueur), float(largeur_barreau), float(vide_max)
    if L <= 0 or b <= 0 or v <= 0:
        raise ValueError("Les dimensions doivent être positives.")

    if nb_impose is None:
        # n barreaux, n+1 vides égaux : (L - n.b) / (n+1) <= v
        n = max(0, math.ceil((L - v) / (b + v) - 1e-9))
    else:
        n = int(nb_impose)
        if n != nb_impose or n < 1:
            raise ValueError("Le nombre de barreaux doit être un entier positif.")
        if n * b >= L:
            raise ValueError("Trop de barreaux pour cette longueur.")
    vide = (L - n * b) / (n + 1)
    entraxe = vide + b
    positions = [vide + b / 2 + i * entraxe for i in range(n)]
    return ResultatEntraxes(n, vide, vide, entraxe, positions, depasse=vide > v + 1e-9)


# --------------------------------------------------------------------------
# ESCALIERS
# --------------------------------------------------------------------------
@dataclass
class OptionEscalier:
    nb_hauteurs: int      # nombre de contremarches (hauteurs de marche)
    nb_girons: int        # nombre de marches (girons) = hauteurs - 1
    hauteur: float        # hauteur d'une marche
    giron: float
    blondel: float        # 2h + g
    reculement: float     # longueur au sol = nb_girons x giron
    angle: float          # pente en degrés
    note: str             # appréciation
    recommande: bool = False


def _note(h, blondel, cible):
    ecart = abs(blondel - cible)
    if 165 <= h <= 185 and ecart <= 10:
        return "Très confortable"
    if 160 <= h <= 190 and ecart <= 20:
        return "Confortable"
    return "Acceptable"


def calcul_escalier(hauteur, h_min=160.0, h_max=200.0, blondel_min=600.0,
                    blondel_max=640.0, blondel_cible=630.0,
                    giron_min=210.0, giron_max=320.0, reculement=None):
    """Propose les solutions possibles pour monter `hauteur` mm.

    Sans reculement : le giron est calculé pour viser blondel_cible.
    Avec reculement (longueur au sol disponible) : giron = reculement / nb_girons,
    on ne garde que les solutions qui respectent Blondel.
    """
    H = float(hauteur)
    if H <= 0:
        raise ValueError("La hauteur à monter doit être positive.")
    if h_min > h_max or blondel_min > blondel_max:
        raise ValueError("Les mini doivent être inférieurs aux maxi.")

    options = []
    n_min = max(1, math.ceil(H / h_max - 1e-9))
    n_max = max(n_min, math.floor(H / h_min + 1e-9))
    for n in range(n_min, n_max + 1):
        h = H / n
        if not (h_min - 1e-9 <= h <= h_max + 1e-9):
            continue
        nb_g = n - 1
        if reculement:
            if nb_g == 0:
                continue
            g = float(reculement) / nb_g
        else:
            # Giron visé, borné par les limites de giron et de Blondel
            g = blondel_cible - 2 * h
            g = min(max(g, giron_min, blondel_min - 2 * h), giron_max, blondel_max - 2 * h)
        bl = 2 * h + g
        if not (blondel_min - 1e-6 <= bl <= blondel_max + 1e-6):
            continue
        if not (giron_min - 1e-6 <= g <= giron_max + 1e-6):
            continue
        options.append(OptionEscalier(
            nb_hauteurs=n, nb_girons=nb_g, hauteur=h, giron=g, blondel=bl,
            reculement=nb_g * g, angle=math.degrees(math.atan2(h, g)),
            note=_note(h, bl, blondel_cible)))

    if options:
        # Recommandée : Blondel le plus proche de la cible, puis hauteur proche de 175
        best = min(options, key=lambda o: (abs(o.blondel - blondel_cible), abs(o.hauteur - 175)))
        best.recommande = True
    return options


# --------------------------------------------------------------------------
# PERÇAGES
# --------------------------------------------------------------------------
@dataclass
class RepartitionTrous:
    nb_trous: int
    entraxe: float          # entraxe réel (0 si un seul trou)
    positions: list         # axes des trous depuis le bord
    alertes: list = field(default_factory=list)


def repartition_trous(longueur, distance_bord, diametre, entraxe_approx=None, nb_trous=None):
    """Répartit des trous sur une longueur de tôle, dans une direction.

    Le premier et le dernier trou sont à `distance_bord` (bord -> axe du trou).
    Donner soit `entraxe_approx` (le nombre de trous est déduit et l'entraxe
    ajusté pour tomber juste), soit `nb_trous`.
    """
    L, e, d = float(longueur), float(distance_bord), float(diametre)
    if L <= 0 or d <= 0 or e < 0:
        raise ValueError("Les dimensions doivent être positives.")
    utile = L - 2 * e
    if utile < 0:
        raise ValueError("La distance du 1er trou est trop grande pour la tôle.")
    if (entraxe_approx is None) == (nb_trous is None):
        raise ValueError("Donner soit un entraxe, soit un nombre de trous.")

    if nb_trous is not None:
        n = int(nb_trous)
        if n != nb_trous or n < 1:
            raise ValueError("Le nombre de trous doit être un entier positif.")
    else:
        a = float(entraxe_approx)
        if a <= 0:
            raise ValueError("L'entraxe doit être positif.")
        n = max(1, math.floor(utile / a + 0.5) + 1) if utile > 0 else 1

    if n == 1:
        entraxe = 0.0
        positions = [L / 2]
    else:
        if utile == 0:
            raise ValueError("Pas de place pour plusieurs trous.")
        entraxe = utile / (n - 1)
        positions = [e + i * entraxe for i in range(n)]

    alertes = []
    if n > 1 and e < d / 2 + 1e-9:
        alertes.append("le trou déborde de la tôle (distance au bord < rayon)")
    elif n > 1 and e < d:
        alertes.append("trou très près du bord (distance au bord < diamètre)")
    if n > 1 and entraxe <= d + 1e-9:
        alertes.append("les trous se touchent (entraxe ≤ diamètre)")
    return RepartitionTrous(n, entraxe, positions, alertes)


def trous_peripherie(positions_x, positions_y):
    """Ne garde que les trous du tour de la tôle (première/dernière rangée
    et première/dernière colonne). Renvoie une liste de (x, y)."""
    xs, ys = list(positions_x), list(positions_y)
    if not xs or not ys:
        return []
    bords_x = {xs[0], xs[-1]}
    bords_y = {ys[0], ys[-1]}
    return [(x, y) for x in xs for y in ys if x in bords_x or y in bords_y]
