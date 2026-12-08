"""Appli Métallier : Entraxes de barreaux, Escaliers (Blondel) et Perçages.

Lancement : python app.py
"""
import tkinter as tk
from tkinter import ttk

from calculs import calcul_entraxes, calcul_escalier, repartition_trous, trous_peripherie

# Palette
BG = "#eef0f3"
CARD = "#ffffff"
ACCENT = "#d9661f"       # orange acier chaud
ACCENT_DARK = "#b4521a"
TEXT = "#22262e"
MUTED = "#6b7280"
STEEL = "#4b5563"
OK = "#1f8a4c"
ERR = "#c0392b"
FONT = "Segoe UI"
FIELD_BG = "#f7f8fa"
BORDER = "#d5d9e0"
ACCENT_LIGHT = "#fdeee4"


def fmt(x, dec=1):
    """Nombre au format français."""
    s = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    if dec and s.endswith("," + "0" * dec):
        s = s[: -(dec + 1)]
    return s


def lire(var, defaut=None):
    """Lit un champ numérique (accepte la virgule). Lève ValueError si invalide."""
    t = var.get().strip().replace(",", ".").replace(" ", "")
    if t == "":
        if defaut is not None:
            return defaut
        raise ValueError("Champ vide")
    return float(t)


class Champ(tk.Frame):
    """Libellé + saisie + unité, style « carte »."""

    def __init__(self, parent, libelle, var, unite="mm", aide=None, largeur=10):
        bg = parent.cget("background") if isinstance(parent, tk.Frame) else CARD
        super().__init__(parent, bg=CARD)
        tk.Label(self, text=libelle, bg=CARD, fg=TEXT, font=(FONT, 10, "bold"), anchor="w").grid(
            row=0, column=0, columnspan=2, sticky="w")
        self.entry = tk.Entry(self, textvariable=var, width=largeur, font=(FONT, 14), justify="right",
                              relief="flat", bg=FIELD_BG, fg=TEXT, insertbackground=ACCENT,
                              highlightthickness=2, highlightbackground=BORDER, highlightcolor=ACCENT,
                              disabledbackground="#eceef1", disabledforeground="#a0a6b0")
        self.entry.grid(row=1, column=0, sticky="we", pady=(4, 0), ipady=5, ipadx=6)
        tk.Label(self, text=unite, bg=CARD, fg=MUTED, font=(FONT, 10)).grid(row=1, column=1, sticky="w", padx=(8, 0))
        if aide:
            tk.Label(self, text=aide, bg=CARD, fg=MUTED, font=(FONT, 9), wraplength=250, justify="left",
                     anchor="w").grid(row=2, column=0, columnspan=2, sticky="w", pady=(3, 0))
        self.columnconfigure(0, weight=1)
        self.entry.bind("<FocusIn>", lambda e: self.entry.select_range(0, "end"))


class Stat(ttk.Frame):
    """Grand chiffre résultat."""

    def __init__(self, parent, titre):
        super().__init__(parent, style="Card.TFrame")
        ttk.Label(self, text=titre, style="StatTitle.TLabel").pack(anchor="w")
        self.valeur = ttk.Label(self, text="–", style="Stat.TLabel")
        self.valeur.pack(anchor="w")

    def set(self, txt):
        self.valeur.configure(text=txt)


def carte(parent, titre=None):
    f = ttk.Frame(parent, style="Card.TFrame", padding=18)
    if titre:
        tete = ttk.Frame(f, style="Card.TFrame")
        tete.pack(fill="x", pady=(0, 12))
        tk.Frame(tete, bg=ACCENT, width=4, height=20).pack(side="left", padx=(0, 8))
        ttk.Label(tete, text=titre, style="CardTitle.TLabel").pack(side="left")
    return f


def sous_titre(parent, texte):
    ttk.Label(parent, text=texte, style="Sub.TLabel").pack(anchor="w", pady=(14, 4))


# ==========================================================================
# Onglet ENTRAXES
# ==========================================================================
class OngletEntraxes(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="TFrame", padding=16)
        self.v_long = tk.StringVar(value="2000")
        self.v_larg = tk.StringVar(value="20")
        self.v_vide = tk.StringVar(value="110")
        self.v_mode = tk.StringVar(value="auto")
        self.v_nb = tk.StringVar(value="15")
        self.resultat = None

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # --- Saisie
        gauche = carte(self, "Données")
        gauche.grid(row=0, column=0, sticky="nsw", padx=(0, 16))
        Champ(gauche, "Longueur libre entre montants", self.v_long).pack(fill="x", pady=4)
        Champ(gauche, "Largeur du barreau", self.v_larg, aide="Côté vu en élévation (ex. 20 pour un carré de 20).").pack(fill="x", pady=4)
        Champ(gauche, "Vide maxi entre barreaux", self.v_vide, aide="110 mm maxi pour un garde-corps (NF P01-012).").pack(fill="x", pady=4)

        ttk.Label(gauche, text="Nombre de barreaux", style="Field.TLabel").pack(anchor="w", pady=(12, 2))
        ttk.Radiobutton(gauche, text="Calcul automatique", value="auto", variable=self.v_mode,
                        command=self.calculer, style="Card.TRadiobutton").pack(anchor="w")
        ttk.Radiobutton(gauche, text="Nombre imposé", value="impose", variable=self.v_mode,
                        command=self.calculer, style="Card.TRadiobutton").pack(anchor="w")
        self.champ_nb = Champ(gauche, "Nombre de barreaux", self.v_nb, unite="")
        self.champ_nb.pack(fill="x", pady=4)

        self.msg = ttk.Label(gauche, text="", style="Err.TLabel", wraplength=240)
        self.msg.pack(anchor="w", pady=(10, 0))

        # --- Résultats
        droite = carte(self, "Résultat")
        droite.grid(row=0, column=1, sticky="nsew")
        stats = ttk.Frame(droite, style="Card.TFrame")
        stats.pack(fill="x")
        self.s_nb = Stat(stats, "Barreaux")
        self.s_ent = Stat(stats, "Entraxe")
        self.s_vide = Stat(stats, "Vide entre barreaux (et aux extrémités)")
        for i, s in enumerate((self.s_nb, self.s_ent, self.s_vide)):
            s.grid(row=0, column=i, sticky="w", padx=(0, 36))
        self.alerte = ttk.Label(droite, text="", style="Warn.TLabel", wraplength=700)
        self.alerte.pack(anchor="w", pady=(8, 0))

        self.canvas = tk.Canvas(droite, height=260, bg=CARD, highlightthickness=0)
        self.canvas.pack(fill="x", pady=(10, 0))
        self.canvas.bind("<Configure>", lambda e: self.dessiner())

        for v in (self.v_long, self.v_larg, self.v_vide, self.v_nb):
            v.trace_add("write", lambda *a: self.calculer())
        self.calculer()

    def calculer(self):
        impose = self.v_mode.get() == "impose"
        self.champ_nb.entry.configure(state="normal" if impose else "disabled")
        try:
            nb = lire(self.v_nb) if impose else None
            r = calcul_entraxes(lire(self.v_long), lire(self.v_larg), lire(self.v_vide), nb)
        except ValueError as e:
            self.resultat = None
            self.msg.configure(text=str(e) if "Champ" not in str(e) and "float" not in str(e)
                               else "Saisir des nombres valides.")
            for s in (self.s_nb, self.s_ent, self.s_vide):
                s.set("–")
            self.alerte.configure(text="")
            self.dessiner()
            return
        self.msg.configure(text="")
        self.resultat = r
        self.s_nb.set(str(r.nb_barreaux))
        self.s_ent.set(f"{fmt(r.entraxe, 2)} mm")
        self.s_vide.set(f"{fmt(r.vide, 2)} mm")
        self.alerte.configure(text=f"Attention : le vide dépasse le vide maxi de {fmt(lire(self.v_vide), 1)} mm."
                              if r.depasse else "")
        if not impose and self.v_nb.get() != str(r.nb_barreaux):
            self.v_nb.set(str(r.nb_barreaux))  # pré-remplit le nombre imposé
        self.dessiner()

    def dessiner(self):
        c = self.canvas
        c.delete("all")
        w = c.winfo_width()
        h = c.winfo_height()
        if w < 50 or h < 80 or not self.resultat:
            return
        r = self.resultat
        L = lire(self.v_long)
        b = lire(self.v_larg)
        marge = 30
        poteau = 14
        x0, x1 = marge + poteau, w - marge - poteau
        k = (x1 - x0) / L
        haut, bas_ = 24, h - 60
        c.create_rectangle(marge, haut - 8, w - marge, haut, fill=STEEL, outline="")
        c.create_rectangle(x0, bas_, x1, bas_ + 6, fill=STEEL, outline="")
        c.create_rectangle(marge, haut, x0, bas_ + 20, fill=STEEL, outline="")
        c.create_rectangle(x1, haut, w - marge, bas_ + 20, fill=STEEL, outline="")
        for p in r.positions:
            xa = x0 + (p - b / 2) * k
            xb = x0 + (p + b / 2) * k
            c.create_rectangle(xa, haut, max(xb, xa + 1.5), bas_, fill=ACCENT, outline="")
        y = bas_ + 38
        c.create_line(x0, y, x1, y, fill=MUTED, arrow="both")
        c.create_text((x0 + x1) / 2, y - 9, text=f"{fmt(L, 1)} mm  ·  {r.nb_barreaux} barreaux  ·  entraxe {fmt(r.entraxe, 2)}",
                      fill=TEXT, font=(FONT, 9))


# ==========================================================================
# Onglet ESCALIERS
# ==========================================================================
class OngletEscaliers(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="TFrame", padding=16)
        self.v_h = tk.StringVar(value="2700")
        self.v_use_rec = tk.BooleanVar(value=False)
        self.v_rec = tk.StringVar(value="3500")
        self.v_hmin = tk.StringVar(value="160")
        self.v_hmax = tk.StringVar(value="200")
        self.v_bmin = tk.StringVar(value="600")
        self.v_bmax = tk.StringVar(value="640")
        self.v_bcib = tk.StringVar(value="630")
        self.v_gmin = tk.StringVar(value="210")
        self.v_gmax = tk.StringVar(value="320")
        self.options = []

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # --- Saisie
        gauche = carte(self, "Données")
        gauche.grid(row=0, column=0, sticky="nsw", padx=(0, 16))
        Champ(gauche, "Hauteur à monter (sol fini à sol fini)", self.v_h).pack(fill="x", pady=4)
        ttk.Checkbutton(gauche, text="Reculement imposé (longueur au sol)", variable=self.v_use_rec,
                        command=self.calculer, style="Card.TCheckbutton").pack(anchor="w", pady=(10, 0))
        self.champ_rec = Champ(gauche, "Reculement disponible", self.v_rec,
                               aide="Du nez de la 1re marche au nez de la dernière.")
        self.champ_rec.pack(fill="x", pady=4)

        ttk.Label(gauche, text="Réglages", style="CardTitle.TLabel").pack(anchor="w", pady=(14, 4))
        grille = ttk.Frame(gauche, style="Card.TFrame")
        grille.pack(fill="x")
        for i, (lib, var) in enumerate((("Hauteur marche mini", self.v_hmin), ("Hauteur marche maxi", self.v_hmax),
                                        ("Giron mini", self.v_gmin), ("Giron maxi", self.v_gmax),
                                        ("Blondel mini", self.v_bmin), ("Blondel maxi", self.v_bmax))):
            Champ(grille, lib, var).grid(row=i // 2, column=i % 2, sticky="we", padx=(0, 10), pady=3)
        Champ(gauche, "Blondel visé (2h + g)", self.v_bcib).pack(fill="x", pady=4)

        self.msg = ttk.Label(gauche, text="", style="Err.TLabel", wraplength=260)
        self.msg.pack(anchor="w", pady=(8, 0))

        # --- Résultats
        droite = ttk.Frame(self, style="TFrame")
        droite.grid(row=0, column=1, sticky="nsew")
        droite.rowconfigure(1, weight=1)
        droite.columnconfigure(0, weight=1)

        haut = carte(droite, "Solution recommandée")
        haut.grid(row=0, column=0, sticky="we")
        stats = ttk.Frame(haut, style="Card.TFrame")
        stats.pack(fill="x")
        self.s_nb = Stat(stats, "Hauteurs / marches")
        self.s_h = Stat(stats, "Hauteur de marche")
        self.s_g = Stat(stats, "Giron")
        self.s_bl = Stat(stats, "Blondel 2h + g")
        self.s_rec = Stat(stats, "Reculement")
        for i, s in enumerate((self.s_nb, self.s_h, self.s_g, self.s_bl, self.s_rec)):
            s.grid(row=0, column=i, sticky="w", padx=(0, 18))
        self.canvas = tk.Canvas(haut, height=190, bg=CARD, highlightthickness=0)
        self.canvas.pack(fill="x", pady=(12, 0))
        self.canvas.bind("<Configure>", lambda e: self.dessiner())

        liste = carte(droite, "Toutes les options, en mm (cliquer pour afficher)")
        liste.grid(row=1, column=0, sticky="nsew", pady=(16, 0))
        cols = ("nb", "h", "g", "bl", "rec", "angle", "note")
        self.table = ttk.Treeview(liste, columns=cols, show="headings", height=6, selectmode="browse")
        for col, titre, larg in (("nb", "Haut. / marches", 105), ("h", "Hauteur", 85), ("g", "Giron", 80),
                                 ("bl", "Blondel", 85), ("rec", "Reculement", 105),
                                 ("angle", "Pente", 55), ("note", "Confort", 135)):
            self.table.heading(col, text=titre)
            self.table.column(col, width=larg, minwidth=50, anchor="center", stretch=True)
        self.table.tag_configure("reco", background="#fde9dc")
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.selection)

        for v in (self.v_h, self.v_rec, self.v_hmin, self.v_hmax, self.v_bmin, self.v_bmax,
                  self.v_bcib, self.v_gmin, self.v_gmax):
            v.trace_add("write", lambda *a: self.calculer())
        self.affiche = None
        self.calculer()

    def calculer(self):
        use_rec = self.v_use_rec.get()
        self.champ_rec.entry.configure(state="normal" if use_rec else "disabled")
        self.table.delete(*self.table.get_children())
        self.options = []
        try:
            opts = calcul_escalier(
                lire(self.v_h), lire(self.v_hmin), lire(self.v_hmax), lire(self.v_bmin), lire(self.v_bmax),
                lire(self.v_bcib), lire(self.v_gmin), lire(self.v_gmax),
                reculement=lire(self.v_rec) if use_rec else None)
        except ValueError as e:
            self.msg.configure(text=str(e) if "float" not in str(e) and "Champ" not in str(e)
                               else "Saisir des nombres valides.")
            self.afficher(None)
            return
        self.options = opts
        if not opts:
            self.msg.configure(text="Aucune solution avec ces réglages. Élargir les limites"
                               + (" ou modifier le reculement." if use_rec else "."))
            self.afficher(None)
            return
        self.msg.configure(text="")
        reco = None
        for i, o in enumerate(opts):
            iid = str(i)
            self.table.insert("", "end", iid=iid, tags=("reco",) if o.recommande else (), values=(
                f"{o.nb_hauteurs} / {o.nb_girons}", fmt(o.hauteur, 1), fmt(o.giron, 1), fmt(o.blondel, 1),
                fmt(o.reculement, 0), f"{fmt(o.angle, 1)}°", ("★ " if o.recommande else "") + o.note))
            if o.recommande:
                reco = iid
        self.table.selection_set(reco)
        self.afficher(opts[int(reco)])

    def selection(self, _e=None):
        sel = self.table.selection()
        if sel and self.options:
            self.afficher(self.options[int(sel[0])])

    def afficher(self, o):
        self.affiche = o
        if o is None:
            for s in (self.s_nb, self.s_h, self.s_g, self.s_bl, self.s_rec):
                s.set("–")
        else:
            self.s_nb.set(f"{o.nb_hauteurs} / {o.nb_girons}")
            self.s_h.set(f"{fmt(o.hauteur, 1)} mm")
            self.s_g.set(f"{fmt(o.giron, 1)} mm")
            self.s_bl.set(f"{fmt(o.blondel, 1)} mm")
            self.s_rec.set(f"{fmt(o.reculement, 0)} mm")
        self.dessiner()

    def dessiner(self):
        c = self.canvas
        c.delete("all")
        w, hc = c.winfo_width(), int(c["height"])
        o = self.affiche
        if w < 50 or o is None:
            return
        H = o.nb_hauteurs * o.hauteur
        R = o.reculement + o.giron  # un palier d'arrivée pour la lisibilité
        k = min((w - 120) / R, (hc - 40) / H)
        x0, y0 = 60, hc - 20
        pts = [(x0 - 40, y0), (x0, y0)]
        x, y = x0, y0
        for i in range(o.nb_hauteurs):
            y -= o.hauteur * k
            pts.append((x, y))
            if i < o.nb_hauteurs - 1:
                x += o.giron * k
            else:
                x += 50
            pts.append((x, y))
        c.create_line(*[v for p in pts for v in p], fill=ACCENT, width=3)
        c.create_line(x0 - 40, y0, x0 + o.reculement * k + 50, y0, fill=MUTED, dash=(3, 3))
        # cotes
        xr = x0 + o.reculement * k + 70
        c.create_line(xr, y0, xr, y0 - H * k, fill=MUTED, arrow="both")
        c.create_text(xr + 6, y0 - H * k / 2, text=f"{fmt(H, 0)}", anchor="w", fill=TEXT, font=(FONT, 9))
        c.create_text(x0 + o.reculement * k / 2, y0 + 10,
                      text=f"Reculement {fmt(o.reculement, 0)} mm", fill=TEXT, font=(FONT, 9))
        c.create_text(x0 - 40, 10, anchor="nw", fill=MUTED, font=(FONT, 9),
                      text=f"{o.nb_hauteurs} × {fmt(o.hauteur, 1)}  ·  {o.nb_girons} × {fmt(o.giron, 1)}  ·  pente {fmt(o.angle, 1)}°")


# ==========================================================================
# Onglet PERÇAGES
# ==========================================================================
class Direction:
    """Saisie d'une direction de perçage (X ou Y)."""

    def __init__(self, onglet, parent, titre, bord, valeur, nb):
        self.v_bord = tk.StringVar(value=bord)
        self.v_mode = tk.StringVar(value="entraxe")
        self.v_val = tk.StringVar(value=valeur)
        self.v_nb = tk.StringVar(value=nb)
        cadre = ttk.Frame(parent, style="Card.TFrame")
        ttk.Label(cadre, text=titre, style="Sub.TLabel").pack(anchor="w", pady=(0, 4))
        Champ(cadre, "Distance bord → 1er trou", self.v_bord, aide="Jusqu'à l'axe du trou, identique des 2 côtés.").pack(fill="x", pady=3)
        ttk.Radiobutton(cadre, text="Entraxe approximatif", value="entraxe", variable=self.v_mode,
                        command=onglet.calculer, style="Card.TRadiobutton").pack(anchor="w", pady=(6, 0))
        ttk.Radiobutton(cadre, text="Nombre de trous", value="nombre", variable=self.v_mode,
                        command=onglet.calculer, style="Card.TRadiobutton").pack(anchor="w")
        self.champ_val = Champ(cadre, "Entraxe souhaité", self.v_val)
        self.champ_val.pack(fill="x", pady=3)
        self.champ_nb = Champ(cadre, "Nombre de trous", self.v_nb, unite="")
        self.champ_nb.pack(fill="x", pady=3)
        self.cadre = cadre
        for v in (self.v_bord, self.v_val, self.v_nb):
            v.trace_add("write", lambda *a: onglet.calculer())

    def calculer(self, longueur, diametre):
        par_nombre = self.v_mode.get() == "nombre"
        self.champ_val.entry.configure(state="disabled" if par_nombre else "normal")
        self.champ_nb.entry.configure(state="normal" if par_nombre else "disabled")
        if par_nombre:
            r = repartition_trous(longueur, lire(self.v_bord), diametre, nb_trous=lire(self.v_nb))
        else:
            r = repartition_trous(longueur, lire(self.v_bord), diametre, entraxe_approx=lire(self.v_val))
            if self.v_nb.get() != str(r.nb_trous):
                self.v_nb.set(str(r.nb_trous))
        return r


class OngletPercages(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="TFrame", padding=16)
        self.v_L = tk.StringVar(value="600")
        self.v_l = tk.StringVar(value="300")
        self.v_d = tk.StringVar(value="14")
        self.rx = self.ry = None

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        gauche = carte(self, "Données")
        gauche.grid(row=0, column=0, sticky="nsw", padx=(0, 16))
        haut = ttk.Frame(gauche, style="Card.TFrame")
        haut.pack(fill="x")
        Champ(haut, "Longueur tôle (X)", self.v_L, largeur=7).grid(row=0, column=0, sticky="we", padx=(0, 10))
        Champ(haut, "Largeur tôle (Y)", self.v_l, largeur=7).grid(row=0, column=1, sticky="we", padx=(0, 10))
        Champ(haut, "Ø des trous", self.v_d, largeur=5).grid(row=0, column=2, sticky="we")
        dirs = ttk.Frame(gauche, style="Card.TFrame")
        dirs.pack(fill="x", pady=(14, 0))
        self.dx = Direction(self, dirs, "Sens longueur (X)", "40", "150", "4")
        self.dy = Direction(self, dirs, "Sens largeur (Y)", "40", "150", "2")
        self.dx.cadre.grid(row=0, column=0, sticky="n", padx=(0, 18))
        self.dy.cadre.grid(row=0, column=1, sticky="n")
        self.msg = ttk.Label(gauche, text="", style="Err.TLabel", wraplength=420)
        self.msg.pack(anchor="w", pady=(10, 0))

        droite = carte(self, "Résultat")
        droite.grid(row=0, column=1, sticky="nsew")
        stats = ttk.Frame(droite, style="Card.TFrame")
        stats.pack(fill="x")
        self.s_tot = Stat(stats, "Trous (en périphérie)")
        self.s_x = Stat(stats, "Sens X : trous × entraxe")
        self.s_y = Stat(stats, "Sens Y : trous × entraxe")
        for i, st in enumerate((self.s_tot, self.s_x, self.s_y)):
            st.grid(row=0, column=i, sticky="w", padx=(0, 36))
        self.alerte = ttk.Label(droite, text="", style="Warn.TLabel", wraplength=640)
        self.alerte.pack(anchor="w", pady=(6, 0))
        self.canvas = tk.Canvas(droite, bg=CARD, highlightthickness=0, height=330)
        self.canvas.pack(fill="both", expand=True, pady=(8, 0))
        self.canvas.bind("<Configure>", lambda e: self.dessiner())

        for v in (self.v_L, self.v_l, self.v_d):
            v.trace_add("write", lambda *a: self.calculer())
        self.calculer()

    def calculer(self):
        if not hasattr(self, "dy") or not hasattr(self, "canvas"):
            return
        try:
            L, l, d = lire(self.v_L), lire(self.v_l), lire(self.v_d)
            rx = self.dx.calculer(L, d)
            ry = self.dy.calculer(l, d)
        except ValueError as e:
            self.rx = self.ry = None
            self.msg.configure(text=str(e) if "Champ" not in str(e) and "float" not in str(e)
                               else "Saisir des nombres valides.")
            for st in (self.s_tot, self.s_x, self.s_y):
                st.set("–")
            self.alerte.configure(text="")
            self.dessiner()
            return
        self.msg.configure(text="")
        self.rx, self.ry, self.L, self.l, self.d = rx, ry, L, l, d
        self.trous = trous_peripherie(rx.positions, ry.positions)
        self.s_tot.set(str(len(self.trous)))
        self.s_x.set(f"{rx.nb_trous} × {fmt(rx.entraxe, 2)}" if rx.nb_trous > 1 else "1 (centré)")
        self.s_y.set(f"{ry.nb_trous} × {fmt(ry.entraxe, 2)}" if ry.nb_trous > 1 else "1 (centré)")
        al = [f"Sens X : {a}" for a in rx.alertes] + [f"Sens Y : {a}" for a in ry.alertes]
        self.alerte.configure(text="Attention : " + " ; ".join(al) + "." if al else "")
        self.dessiner()

    def chaine(self, c, pts, valeurs, horizontal, base, k, origine):
        """Chaîne de cotes : traits de rappel + valeur de chaque segment."""
        n = len(pts)
        for i, p in enumerate(pts):
            if horizontal:
                x = origine + p * k
                c.create_line(x, base - 5, x, base + 5, fill=MUTED)
            else:
                y = origine - p * k
                c.create_line(base - 5, y, base + 5, y, fill=MUTED)
        if horizontal:
            c.create_line(origine + pts[0] * k, base, origine + pts[-1] * k, base, fill=MUTED)
        else:
            c.create_line(base, origine - pts[0] * k, base, origine - pts[-1] * k, fill=MUTED)
        for (a, b), txt in zip(zip(pts, pts[1:]), valeurs):
            if txt is None:
                continue
            m = (a + b) / 2
            if horizontal:
                c.create_text(origine + m * k, base - 10, text=txt, fill=TEXT, font=(FONT, 9))
            else:
                c.create_text(base - 10, origine - m * k, text=txt, fill=TEXT, font=(FONT, 9), angle=90)

    def segments(self, r, longueur):
        """Points et libellés : bord, entraxes regroupés, bord."""
        p = r.positions
        if r.nb_trous == 1:
            return [0, p[0], longueur], [fmt(p[0], 1), fmt(longueur - p[0], 1)]
        if r.nb_trous == 2:
            return [0, p[0], p[1], longueur], [fmt(p[0], 1), fmt(r.entraxe, 2), fmt(longueur - p[1], 1)]
        return [0, p[0], p[-1], longueur], [fmt(p[0], 1), f"{r.nb_trous - 1} × {fmt(r.entraxe, 2)}",
                                            fmt(longueur - p[-1], 1)]

    def dessiner(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 80 or h < 80 or not self.rx:
            return
        L, l, d = self.L, self.l, self.d
        mg_g, mg_d, mg_h, mg_b = 80, 30, 70, 20
        k = min((w - mg_g - mg_d) / L, (h - mg_h - mg_b) / l)
        x0 = mg_g + ((w - mg_g - mg_d) - L * k) / 2
        y0 = mg_h
        yb = y0 + l * k  # bas de la tôle (origine Y)
        c.create_rectangle(x0 + 4, y0 + 4, x0 + L * k + 4, yb + 4, fill="#d9dde3", outline="")
        c.create_rectangle(x0, y0, x0 + L * k, yb, fill="#c5ccd6", outline=STEEL, width=2)
        r = max(d * k / 2, 2.5)
        for px, py in self.trous:
            cx, cy = x0 + px * k, yb - py * k
            c.create_oval(cx - r, cy - r, cx + r, cy + r, fill="white", outline=ACCENT, width=2)
        # cotes X : chaîne (bord / entraxes / bord) puis cote totale
        pts, vals = self.segments(self.rx, L)
        self.chaine(c, pts, vals, True, y0 - 18, k, x0)
        self.chaine(c, [0, L], [f"{fmt(L, 1)} mm"], True, y0 - 46, k, x0)
        # cotes Y
        pts, vals = self.segments(self.ry, l)
        self.chaine(c, pts, vals, False, x0 - 20, k, yb)
        self.chaine(c, [0, l], [f"{fmt(l, 1)} mm"], False, x0 - 50, k, yb)


# ==========================================================================
def style(root):
    s = ttk.Style(root)
    s.theme_use("clam")
    root.configure(bg=BG)
    s.configure(".", font=(FONT, 10), background=BG, foreground=TEXT)
    s.configure("TFrame", background=BG)
    s.configure("Card.TFrame", background=CARD)
    s.configure("CardTitle.TLabel", background=CARD, foreground=TEXT, font=(FONT, 13, "bold"))
    s.configure("Sub.TLabel", background=CARD, foreground=ACCENT_DARK, font=(FONT, 11, "bold"))
    s.configure("Cotes.TLabel", background=CARD, foreground=TEXT, font=(FONT, 10))
    s.configure("Field.TLabel", background=CARD, foreground=TEXT, font=(FONT, 10, "bold"))
    s.configure("Unit.TLabel", background=CARD, foreground=MUTED)
    s.configure("Help.TLabel", background=CARD, foreground=MUTED, font=(FONT, 8))
    s.configure("Err.TLabel", background=CARD, foreground=ERR)
    s.configure("Warn.TLabel", background=CARD, foreground=ERR, font=(FONT, 11, "bold"))
    s.configure("StatTitle.TLabel", background=CARD, foreground=MUTED, font=(FONT, 9))
    s.configure("Stat.TLabel", background=CARD, foreground=ACCENT, font=(FONT, 18, "bold"))
    s.configure("Card.TRadiobutton", background=CARD, font=(FONT, 10), indicatorcolor="white")
    s.configure("Card.TCheckbutton", background=CARD, font=(FONT, 10), indicatorcolor="white")
    s.map("Card.TRadiobutton", indicatorcolor=[("selected", ACCENT)])
    s.map("Card.TCheckbutton", indicatorcolor=[("selected", ACCENT)])
    s.map("Card.TRadiobutton", background=[("active", CARD)])
    s.map("Card.TCheckbutton", background=[("active", CARD)])
    s.configure("TEntry", padding=4, fieldbackground="#ffffff")
    s.configure("Accent.TButton", background=ACCENT, foreground="white", borderwidth=0, padding=(14, 6),
                font=(FONT, 10, "bold"))
    s.map("Accent.TButton", background=[("active", ACCENT_DARK)])
    # Onglets natifs masqués : une barre d'onglets maison les remplace
    s.layout("Hidden.TNotebook.Tab", [])
    s.configure("Hidden.TNotebook", background=BG, borderwidth=0, tabmargins=0)
    s.configure("Treeview", rowheight=26, font=(FONT, 10), fieldbackground=CARD, background=CARD)
    s.configure("Treeview.Heading", font=(FONT, 9, "bold"), background="#eef0f3", foreground=TEXT, relief="flat")
    s.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])


class BarreOnglets(tk.Frame):
    """En-tête + onglets de même taille, l'onglet actif en orange."""

    def __init__(self, parent, notebook, noms):
        super().__init__(parent, bg=TEXT)
        self.nb = notebook
        titre = tk.Frame(self, bg=TEXT)
        titre.pack(side="left", padx=(20, 30), pady=10)
        tk.Label(titre, text="Appli Métallier", bg=TEXT, fg="white", font=(FONT, 15, "bold")).pack(anchor="w")
        tk.Label(titre, text="Calculs d'atelier", bg=TEXT, fg="#aab1bd", font=(FONT, 9)).pack(anchor="w")
        self.boutons = []
        for i, nom in enumerate(noms):
            b = tk.Label(self, text=nom, font=(FONT, 12, "bold"), width=12, pady=12, cursor="hand2")
            b.pack(side="left", padx=4, pady=10)
            b.bind("<Button-1>", lambda e, i=i: self.choisir(i))
            b.bind("<Enter>", lambda e, i=i: self.survol(i, True))
            b.bind("<Leave>", lambda e, i=i: self.survol(i, False))
            self.boutons.append(b)
        self.choisir(0)

    def choisir(self, i):
        self.actif = i
        self.nb.select(i)
        for j, b in enumerate(self.boutons):
            b.configure(bg=ACCENT if j == i else "#363b45", fg="white" if j == i else "#cfd4dc")

    def survol(self, i, dedans):
        if i != self.actif:
            self.boutons[i].configure(bg="#454b57" if dedans else "#363b45")


def main():
    root = tk.Tk()
    root.title("Appli Métallier – Entraxes, Escaliers, Perçages")
    root.geometry("1220x800")
    root.minsize(1080, 720)
    style(root)
    nb = ttk.Notebook(root, style="Hidden.TNotebook")
    nb.add(OngletEntraxes(nb), text="Entraxes")
    nb.add(OngletEscaliers(nb), text="Escaliers")
    nb.add(OngletPercages(nb), text="Perçages")
    barre = BarreOnglets(root, nb, ["Entraxes", "Escaliers", "Perçages"])
    barre.pack(fill="x")
    nb.pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
