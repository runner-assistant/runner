"""
runner_reglages.py - Fenêtre de réglage de runner.py (écrit config.json).

Lancer :  pythonw runner_reglages.py   (ou le raccourci « Runner » du Bureau,
          créé automatiquement à la première ouverture)
Les fichiers audio proposés sont ceux du dossier du script et de son sous-dossier « musiques ».
"""

import colorsys
import ctypes
import json
import os
import queue
import re
import urllib.parse
import webbrowser
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    import runner as cl
except ImportError as e:                         # souvent après une mise à jour de Python
    racine = tk.Tk()
    racine.withdraw()
    messagebox.showerror("Runner", f"Bibliothèque Python manquante : {e.name}\n\nRelance installer.bat (dossier de "
                                   "Runner), ou dans un terminal :\npip install -U sounddevice numpy soundfile edge-tts")
    sys.exit(1)

# Applis proposées dans le menu (seules celles trouvées sur le PC apparaissent)
APPS_CONNUES = {
    "VS Code": [r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe",
                r"%ProgramFiles%\Microsoft VS Code\Code.exe"],
    "Chrome": [r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
               r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
               r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"],
    "Firefox": [r"%ProgramFiles%\Mozilla Firefox\firefox.exe"],
    "Edge": [r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"],
    "Discord": [r"%LOCALAPPDATA%\Discord\app-*\Discord.exe"],
    "Spotify": [r"%APPDATA%\Spotify\Spotify.exe"],
    "Obsidian": [r"%LOCALAPPDATA%\Programs\Obsidian\Obsidian.exe",
                 r"%LOCALAPPDATA%\Obsidian\Obsidian.exe"],
    "Steam": [r"%ProgramFiles(x86)%\Steam\steam.exe"],
    "Visual Studio": [r"%ProgramFiles%\Microsoft Visual Studio\*\*\Common7\IDE\devenv.exe"],
    "Unreal Engine": [r"%ProgramFiles%\Epic Games\UE_5*\Engine\Binaries\Win64\UnrealEditor.exe"],
    "Bloc-notes": [r"%WINDIR%\System32\notepad.exe"],
}
CONNUES = {nom: p for nom, pats in APPS_CONNUES.items()
           for p in [next((p for p in pats if cl.chemin(p)), None)] if p}
AUTRE, AUCUNE, PARCOURIR = "Autre…", "(aucune)", "Parcourir…"
SORTIE_AUTO = "Auto (sortie Windows actuelle)"
PYTHON = os.path.join(os.path.dirname(sys.executable), "python.exe")
if not os.path.exists(PYTHON):
    PYTHON = sys.executable
try:                                             # barre des tâches : logo de Runner, pas celui de Python
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Runner.Reglages")
except (AttributeError, OSError):
    pass


# Thème sombre (nuances de gris, accent orangé discret)
FOND, SURFACE, CHAMP, BORDURE = "#181817", "#212120", "#2a2a29", "#393938"
PAGE = "#1b1b1a"                         # fond des pages ; les sections sont des cartes SURFACE
BORD_CARTE = "#313130"                   # bordure fine des cartes
FONCE = "#30302f"                        # contour des champs et menus
BOUTON, BOUTON_SURVOL = "#2a2a29", "#353534"   # boutons (sans bordure) : fond, survol
TEXTE, DISCRET, ACCENT = "#ecebe9", "#9c9c9b", "#d97757"
ETEINT = "#646463"                       # réglage grisé (sans effet dans le mode choisi)
POLICE = ("Segoe UI", 12)


def image_arrondie(racine, fond, sur, largeur=120, hauteur=30, rayon=7):
    """Rectangle arrondi aux bords lisses, ENTIÈREMENT OPAQUE : les coins sont mélangés une fois pour
    toutes avec 'sur', la couleur sur laquelle le bouton est posé. Une image opaque s'affiche
    instantanément (une image semi-transparente ralentissait toute la fenêtre). Large, pour que ttk
    l'étire en peu de morceaux."""
    f, b = cl.hex_rgb(fond), cl.hex_rgb(sur)
    n = 6                                         # sur-échantillonnage des coins seulement

    def couverture(x, y):
        cx = min(max(x, rayon), largeur - rayon)
        cy = min(max(y, rayon), hauteur - rayon)
        return (x - cx) ** 2 + (y - cy) ** 2 <= rayon * rayon

    plein = "#%02x%02x%02x" % f
    lignes = []
    for y in range(hauteur):
        ligne = []
        coin_y = y < rayon or y >= hauteur - rayon
        for x in range(largeur):
            if coin_y and (x < rayon or x >= largeur - rayon):
                c = sum(couverture(x + (i + .5) / n, y + (j + .5) / n) for i in range(n) for j in range(n)) / n ** 2
                ligne.append("#%02x%02x%02x" % tuple(round(fc * c + bc * (1 - c)) for fc, bc in zip(f, b)))
            else:
                ligne.append(plein)
        lignes.append("{" + " ".join(ligne) + "}")
    img = tk.PhotoImage(master=racine, width=largeur, height=hauteur)
    img.put(" ".join(lignes))
    return img


def appliquer_theme(racine):
    """Thème sombre de toute la fenêtre : styles ttk, images arrondies des boutons et du menu de
    gauche, champs et listes des menus déroulants. Les images sont gardées sur 'racine' (sinon
    Python les libère et elles disparaissent de l'écran)."""
    racine.configure(bg=PAGE)
    racine.option_add("*Font", POLICE)
    racine.option_add("*TCombobox*Listbox.background", CHAMP)
    racine.option_add("*TCombobox*Listbox.foreground", TEXTE)
    racine.option_add("*TCombobox*Listbox.selectBackground", BORDURE)
    racine.option_add("*TCombobox*Listbox.selectForeground", TEXTE)
    racine.option_add("*TCombobox*Listbox.font", POLICE)
    racine.option_add("*TCombobox*Listbox.borderWidth", 0)
    st = ttk.Style(racine)
    st.theme_use("clam")
    st.configure(".", background=SURFACE, foreground=TEXTE, font=POLICE, bordercolor=FONCE,
                 lightcolor=CHAMP, darkcolor=CHAMP, troughcolor=CHAMP, focuscolor=SURFACE,
                 fieldbackground=CHAMP, selectbackground=BORDURE, selectforeground=TEXTE,
                 insertcolor=TEXTE, arrowcolor=DISCRET)
    st.configure("Fond.TFrame", background=PAGE)
    st.configure("Fond.TLabel", background=PAGE, foreground=DISCRET)
    st.configure("Discret.TLabel", foreground=DISCRET)
    st.configure("Titre.TLabel", foreground=DISCRET, font=(POLICE[0], 11))
    st.configure("Page.TFrame", background=PAGE)
    st.configure("Carte.TLabel", foreground=TEXTE, font=(POLICE[0], 14, "bold"))

    # Boutons : rectangle aux bords arrondis dessiné en image (normal, survol, appui, grisé),
    # bordure très fine gris foncé. Les boutons du menu de gauche gardent le style plat d'origine.
    # Sans bordure ; au survol, le fond s'éclaircit un peu. Une série d'images par fond sur lequel
    # les boutons sont posés : cartes (TButton), barre du bas (Barre.*), bulles (Bulle.*).
    racine._boutons = []
    for prefixe, sur in (("", SURFACE), ("Barre", PAGE), ("Bulle", CHAMP)):
        img = {cle: image_arrondie(racine, fond, sur) for cle, fond in {
            "normal": BOUTON, "survol": BOUTON_SURVOL, "appui": SURFACE, "grise": SURFACE,
            "accent": ACCENT, "accent_survol": "#e3896b", "accent_appui": "#c76a4d"}.items()}
        racine._boutons.append(img)
        st.element_create(f"{prefixe}Arrondi.fond", "image", img["normal"], ("disabled", img["grise"]),
                          ("pressed", img["appui"]), ("active", img["survol"]), border=9, sticky="nsew")
        st.element_create(f"{prefixe}ArrondiAccent.fond", "image", img["accent"], ("disabled", img["grise"]),
                          ("pressed", img["accent_appui"]), ("active", img["accent_survol"]),
                          border=9, sticky="nsew")
        normal = f"{prefixe}.TButton" if prefixe else "TButton"
        accent = f"{prefixe}Accent.TButton" if prefixe else "Accent.TButton"
        for style, element in ((normal, f"{prefixe}Arrondi.fond"), (accent, f"{prefixe}ArrondiAccent.fond")):
            st.layout(style, [(element, {"sticky": "nsew", "children": [
                ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]})])
            st.configure(style, padding=(12, 4), anchor="center", font=(POLICE[0], 11),
                         foreground=FOND if style == accent else TEXTE)
            st.map(style, foreground=[("disabled", ETEINT)])
    for w in ("TEntry", "TSpinbox"):
        st.configure(w, padding=6, relief="flat", bordercolor=FONCE, lightcolor=CHAMP, darkcolor=CHAMP)
        st.map(w, bordercolor=[("focus", FONCE)], lightcolor=[("focus", CHAMP)],
               darkcolor=[("focus", CHAMP)], foreground=[("disabled", ETEINT)],
               fieldbackground=[("disabled", SURFACE)])
    st.configure("TSpinbox", arrowsize=12, background=CHAMP)

    fleche = tk.PhotoImage(master=racine, width=11, height=7)
    for x in range(11):
        y = min(x, 10 - x)
        for dy in (0, 1):
            if y + dy < 7:
                fleche.put(DISCRET, (x, y + dy))
    racine._fleche = fleche
    st.element_create("Plat.fleche", "image", fleche, sticky="", padding=(6, 0, 12, 0))
    # Champ dessiné par une image unie (assez grande pour n'être collée qu'une fois) : le champ
    # du thème « clam » ajoutait des pixels clairs aux coins. La bordure fine vient du cadre de
    # MenuDeroulant.
    def uni(couleur):
        img = tk.PhotoImage(master=racine, width=700, height=60)
        img.put(couleur, to=(0, 0, 700, 60))
        return img
    racine._champs = champ = {"normal": uni(CHAMP), "grise": uni(SURFACE)}
    st.element_create("Champ.fond", "image", champ["normal"], ("disabled", champ["grise"]),
                      border=0, width=1, height=1, sticky="nsew")   # taille dictée par le texte, pas par l'image
    st.layout("TCombobox", [("Champ.fond", {"sticky": "nswe", "children": [
        ("Plat.fleche", {"side": "right", "sticky": ""}),
        ("Combobox.padding", {"expand": "1", "sticky": "nswe", "children": [
            ("Combobox.textarea", {"sticky": "nswe"})]})]})])
    st.configure("TCombobox", padding=(10, 6, 0, 6), borderwidth=0, bordercolor=CHAMP,
                 lightcolor=CHAMP, darkcolor=CHAMP)
    st.map("TCombobox", fieldbackground=[("disabled", SURFACE), ("readonly", CHAMP)],
           foreground=[("disabled", ETEINT), ("readonly", TEXTE)],
           bordercolor=[("disabled", SURFACE), ("focus", CHAMP)],
           lightcolor=[("disabled", SURFACE), ("focus", CHAMP)],
           darkcolor=[("disabled", SURFACE), ("focus", CHAMP)],
           # pas de surlignage du texte choisi (Tk le sélectionne après chaque choix)
           selectbackground=[("readonly", CHAMP), ("disabled", SURFACE)],
           selectforeground=[("readonly", TEXTE), ("disabled", ETEINT)])
    # Liste déroulante : cadre sombre (au lieu du gris clair par défaut, visible dans les coins)
    st.configure("ComboboxPopdownFrame", background=CHAMP, bordercolor=FONCE, lightcolor=CHAMP,
                 darkcolor=CHAMP, relief="solid", borderwidth=1)
    racine.option_add("*TCombobox*Listbox.highlightThickness", 0)
    racine.option_add("*TCombobox*Listbox.relief", "flat")
    racine.option_add("*TCombobox*Listbox.selectBorderWidth", 0)     # pas de relief clair sur la sélection
    racine.option_add("*TCombobox*Listbox.activeStyle", "none")
    st.configure("TSeparator", background=BORDURE)
    st.configure("Vertical.TScrollbar", background=CHAMP, troughcolor=CHAMP, bordercolor=CHAMP,
                 lightcolor=CHAMP, darkcolor=CHAMP, arrowcolor=DISCRET, gripcount=0)
    st.map("Vertical.TScrollbar", background=[("active", BORDURE)])

    # Menu de gauche : même gris que les cartes ; survol et page choisie en bande pleine largeur,
    # sans bordure ni cadre de focus (fonds unis dessinés par image)
    st.configure("Nav.TFrame", background=SURFACE)

    # Boîtes arrondies (images opaques assez grandes : peu de morceaux à dessiner)
    racine._nav = nav = {cle: image_arrondie(racine, couleur, SURFACE, 200, 44, 8) for cle, couleur in
                         {"normal": SURFACE, "survol": CHAMP, "choisi": BOUTON_SURVOL}.items()}
    st.element_create("Nav.fond", "image", nav["normal"], ("active", nav["survol"]), border=10, sticky="nsew")
    st.element_create("NavSel.fond", "image", nav["choisi"], border=10, sticky="nsew")
    for style, element in (("Nav.TButton", "Nav.fond"), ("NavSel.TButton", "NavSel.fond")):
        st.layout(style, [(element, {"sticky": "nsew", "children": [
            ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "w"})]})]})])
        st.configure(style, anchor="w", padding=(18, 11), font=(POLICE[0], 12))
    st.configure("Nav.TButton", foreground=DISCRET)
    st.map("Nav.TButton", foreground=[("active", TEXTE)])
    st.configure("NavSel.TButton", foreground=TEXTE)


_ICONES = []                                     # icônes Windows chargées (gardées en vie)


def mettre_devant(fenetre):
    """Fenêtre secondaire affichée devant la fenêtre principale, avec le clavier (Windows peut
    sinon l'ouvrir derrière)."""
    fenetre.lift()
    fenetre.attributes("-topmost", True)
    fenetre.after(150, lambda: fenetre.winfo_exists() and fenetre.attributes("-topmost", False))
    fenetre.focus_force()


def ouvrir_une_fois(fenetre, attribut, classe):
    """Ouvre le calibrage ou le mode réglage. Ils utilisent tous deux le micro : si l'un est déjà
    ouvert, il est ramené devant au lieu d'en ouvrir un second."""
    for nom in ("fenetre_calibrage", "fenetre_reglage"):
        deja = getattr(fenetre, nom, None)
        if deja is not None and deja.winfo_exists():
            mettre_devant(deja)
            if nom != attribut:
                fenetre.status.set("Ferme d'abord l'autre fenêtre de test du micro")
            return
    setattr(fenetre, attribut, classe(fenetre))


def icone_nette(fenetre):
    """Logo de la barre de titre et de la barre des tâches chargé par Windows à la taille exacte
    voulue (Tk agrandit une petite image, d'où un logo pixelisé)."""
    if not os.path.exists(cl.ICONE):
        return
    try:
        u32 = ctypes.windll.user32
        u32.LoadImageW.restype = ctypes.c_void_p
        u32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p]
        fenetre.update_idletasks()
        hwnd = u32.GetParent(fenetre.winfo_id())
        for type_icone, metrique in ((0, 49), (1, 11)):     # petite (titre) : SM_CXSMICON ; grande : SM_CXICON
            t = u32.GetSystemMetrics(metrique)
            h = u32.LoadImageW(None, cl.ICONE, 1, t, t, 0x10)  # IMAGE_ICON, LR_LOADFROMFILE
            if h:
                _ICONES.append(h)
                u32.SendMessageW(hwnd, 0x80, type_icone, h)     # WM_SETICON
    except Exception:
        pass


def barre_titre_sombre(racine):
    """Barre de titre de la couleur du fond (Windows 11), ou au moins sombre (Windows 10)."""
    try:
        racine.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(racine.winfo_id())
        regler = ctypes.windll.dwmapi.DwmSetWindowAttribute

        def couleur(hexa):                   # format COLORREF : 0x00BBGGRR
            r, g, b = cl.hex_rgb(hexa)
            return r | g << 8 | b << 16

        for attribut, valeur in ((20, 1), (19, 1),                       # mode sombre
                                 (35, couleur(PAGE)), (34, couleur(PAGE)),  # barre + bordure
                                 (36, couleur(TEXTE))):                   # texte du titre
            regler(hwnd, attribut, ctypes.byref(ctypes.c_int(valeur)), 4)
        racine.withdraw()                    # force Windows 10 à redessiner la barre
        racine.deiconify()
    except Exception:
        pass


def image_icone(racine, symbole, fond, sur, couleur, t, rayon=7):
    """Bouton carré complet (fond arrondi + symbole), calculé pixel par pixel avec anticrénelage :
    symbole lisse et exactement centré."""
    F, S, C = cl.hex_rgb(fond), cl.hex_rgb(sur), cl.hex_rgb(couleur)
    m = t / 2

    def dans_fond(x, y):
        cx, cy = min(max(x, rayon), t - rayon), min(max(y, rayon), t - rayon)
        return (x - cx) ** 2 + (y - cy) ** 2 <= rayon * rayon

    def dans_symbole(x, y):
        dx, dy = x - m, y - m
        if symbole == "croix":                    # deux barres en diagonale
            demi = t * .16
            epaisseur = max(1.7, t * .05)
            return max(abs(dx), abs(dy)) <= demi and min(abs(dx - dy), abs(dx + dy)) <= epaisseur / 2 * 1.4142
        if symbole == "stop":
            return max(abs(dx), abs(dy)) <= t * .15
        # lecture : triangle légèrement décalé à droite (centre optique)
        ax, ay, bx, by, cx, cy = m - t * .15, m - t * .21, m - t * .15, m + t * .21, m + t * .21, m
        d1 = (x - bx) * (ay - by) - (ax - bx) * (y - by)
        d2 = (x - cx) * (by - cy) - (bx - cx) * (y - cy)
        d3 = (x - ax) * (cy - ay) - (cx - ax) * (y - ay)
        return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))

    n, lignes = 4, []
    for y in range(t):
        ligne = []
        for x in range(t):
            pts = [(x + (i + .5) / n, y + (j + .5) / n) for i in range(n) for j in range(n)]
            f = sum(dans_fond(px, py) for px, py in pts) / n ** 2
            k = sum(dans_symbole(px, py) for px, py in pts) / n ** 2
            ligne.append("#%02x%02x%02x" % tuple(round(sc * (1 - f) + fc * (f - k) + cc * k)
                                                 for sc, fc, cc in zip(S, F, C)))
        lignes.append("{" + " ".join(ligne) + "}")
    img = tk.PhotoImage(master=racine, width=t, height=t)
    img.put(" ".join(lignes))
    return img


def sans_coins_arrondis(fenetre):
    """Windows 11 arrondit les fenêtres flottantes (liste des menus déroulants, bulles) et trace
    autour une fine bordure claire : coins et bords clairs. On désactive les deux."""
    try:
        racine = tk._default_root
        ident = int(racine.tk.call("winfo", "id", fenetre)) if isinstance(fenetre, str) else fenetre.winfo_id()
        u32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
        for hwnd in {ident, u32.GetParent(ident), u32.GetAncestor(ident, 2)} - {0, None}:   # 2 : GA_ROOT
            dwm.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(ctypes.c_int(1)), 4)           # pas d'arrondi
            dwm.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(ctypes.c_uint(0xFFFFFFFE)), 4)  # pas de bordure
    except Exception:
        pass


class BoutonIcone(tk.Canvas):
    """Petit bouton carré avec un symbole : « lecture » (triangle), « stop » (carré) ou « croix »
    (supprimer). Tous de la même taille. 'sur' : couleur du fond sur lequel il est posé."""

    def __init__(self, parent, symbole, commande, taille=42, sur=SURFACE):
        super().__init__(parent, width=taille, height=taille, bg=sur, highlightthickness=0,
                         cursor="hand2")
        self.symbole, self.commande, self.t, self.sur = symbole, commande, taille, sur
        self.bind("<Button-1>", lambda e: self.commande())
        self.bind("<Enter>", lambda e: self.dessiner(True))
        self.bind("<Leave>", lambda e: self.dessiner(False))
        self.item = self.create_image(0, 0, anchor="nw")
        self.dessiner(False)

    def dessiner(self, survol):
        t, racine = self.t, self.winfo_toplevel()
        cle = f"_icone_{self.symbole}_{t}_{survol}_{self.sur}"
        if not hasattr(racine, cle):              # image lisse et opaque, faite une fois par symbole et état
            setattr(racine, cle, image_icone(racine, self.symbole, BOUTON_SURVOL if survol else BOUTON,
                                             self.sur, ACCENT if survol else TEXTE, t))
        self.itemconfigure(self.item, image=getattr(racine, cle))


class Curseur(tk.Frame):
    """Curseur dessiné : rail fin, partie remplie orange, gros bouton rond, valeur à droite."""

    def __init__(self, parent, variable, mini, maxi, pas=1, longueur=320, unite=""):
        super().__init__(parent, bg=SURFACE)
        self.var, self.mini, self.maxi, self.pas, self.L = variable, mini, maxi, pas, longueur
        self.unite = f" {unite}" if unite else ""
        self.actif = True
        self.decimales = 0 if pas >= 1 else len(f"{pas:g}".split(".")[1])
        self.c = tk.Canvas(self, width=longueur + 24, height=30, bg=SURFACE, highlightthickness=0,
                           cursor="hand2")
        self.c.pack(side="left")
        self.valeur = tk.Label(self, bg=SURFACE, fg=TEXTE, font=POLICE, width=8, anchor="w")
        self.valeur.pack(side="left", padx=(10, 0))
        for evt in ("<Button-1>", "<B1-Motion>"):
            self.c.bind(evt, lambda e: self.aller(e.x))
        self.c.bind("<MouseWheel>", self.molette)
        variable.trace_add("write", lambda *_: self.dessiner())
        self.dessiner()

    def molette(self, e):
        self.regler(self.lire() + (self.pas if e.delta > 0 else -self.pas))
        return "break"                           # la page ne défile pas en même temps

    def lire(self):
        try:
            return float(self.var.get())
        except (tk.TclError, ValueError):
            return self.mini

    def activer(self, actif):
        self.actif = actif
        self.c.configure(cursor="hand2" if actif else "")
        self.dessiner()

    def regler(self, v):
        if not self.actif:
            return
        v = min(self.maxi, max(self.mini, round(v / self.pas) * self.pas))
        self.var.set(int(round(v)) if self.decimales == 0 else round(v, self.decimales))

    def aller(self, x):
        t = min(1, max(0, (x - 12) / self.L))
        self.regler(self.mini + t * (self.maxi - self.mini))

    def dessiner(self):
        v = self.lire()
        t = (v - self.mini) / ((self.maxi - self.mini) or 1)
        x, y = 12 + t * self.L, 15
        c = self.c
        c.delete("all")
        arrondi(c, 9, y - 3, 14 + self.L, y + 2, 3, fill=CHAMP)                       # rail
        arrondi(c, 9, y - 3, max(14, x + 2), y + 2, 3, fill=ACCENT if self.actif else BORDURE)
        arrondi(c, x - 9, y - 9, x + 8, y + 8, 9, fill=TEXTE if self.actif else ETEINT, outline=FONCE)
        self.valeur.configure(text=f"{v:.{self.decimales}f}{self.unite}", fg=TEXTE if self.actif else ETEINT)


_COINS = {}                                  # coins arrondis déjà calculés (par rayon, couleurs…)
_N_ARRONDI = [0]


def _coins(c, r, fond, bord, epaisseur, sur):
    """Les 4 coins (images r x r opaques, anticrénelées) d'un rectangle arrondi : mélange du fond
    de la forme, de sa bordure et de la couleur 'sur' du Canvas derrière."""
    cle = (str(c.winfo_toplevel()), r, fond, bord, epaisseur, sur)
    if cle in _COINS:
        return _COINS[cle]
    f, b, s = cl.hex_rgb(fond), cl.hex_rgb(bord), cl.hex_rgb(sur)
    n, images = 6, []
    for qx, qy in ((0, 0), (r, 0), (0, r), (r, r)):         # haut-gauche, haut-droit, bas-gauche, bas-droit
        lignes = []
        for y in range(r):
            ligne = []
            for x in range(r):
                ext = inte = 0
                for i in range(n):
                    for j in range(n):
                        d2 = (qx + x + (i + .5) / n - r) ** 2 + (qy + y + (j + .5) / n - r) ** 2
                        ext += d2 <= r * r
                        inte += d2 <= (r - epaisseur) ** 2
                ext, inte = ext / n ** 2, inte / n ** 2
                ligne.append("#%02x%02x%02x" % tuple(
                    round(sc * (1 - ext) + bc * (ext - inte) + fc * inte) for fc, bc, sc in zip(f, b, s)))
            lignes.append("{" + " ".join(ligne) + "}")
        img = tk.PhotoImage(master=c, width=r, height=r)
        img.put(" ".join(lignes))
        images.append(img)
    _COINS[cle] = images
    return images


def arrondi(c, x0, y0, x1, y1, r, fill=None, outline=None, width=1, tags=(), recolorable=False):
    """Rectangle aux coins arrondis LISSES sur un Canvas (coins en images anticrénelées, côtés en
    rectangles nets). (x0, y0)-(x1, y1) : premier et dernier pixel couverts. Renvoie le tag de la forme."""
    _N_ARRONDI[0] += 1
    tag = f"arrondi{_N_ARRONDI[0]}"
    tags = (tag,) + ((tags,) if isinstance(tags, str) else tuple(tags))
    fond = fill or c.cget("bg")
    bord = outline or fond
    ep = max(1, round(width)) if outline and outline != fond else 0
    x0, y0, x1, y1 = round(x0), round(y0), round(x1) + 1, round(y1) + 1
    r = max(1, min(round(r), (x1 - x0) // 2, (y1 - y0) // 2))
    rect = lambda a, b, cc, d, coul, role: (cc > a and d > b) and c.create_rectangle(
        a, b, cc, d, fill=coul, outline="", width=0, tags=tags + (f"{tag}_{role}",))
    rect(x0, y0 + r, x1, y1 - r, fond, "corps")              # corps de la forme
    rect(x0 + r, y0, x1 - r, y1, fond, "corps")
    if ep:                                                   # bordure des côtés droits
        rect(x0 + r, y0, x1 - r, y0 + ep, bord, "bord")
        rect(x0 + r, y1 - ep, x1 - r, y1, bord, "bord")
        rect(x0, y0 + r, x0 + ep, y1 - r, bord, "bord")
        rect(x1 - ep, y0 + r, x1, y1 - r, bord, "bord")
    for k, (x, y) in enumerate(((x0, y0), (x1 - r, y0), (x0, y1 - r), (x1 - r, y1 - r))):
        c.create_image(x, y, image=_coins(c, r, fond, bord, ep, c.cget("bg"))[k], anchor="nw",
                       tags=tags + (f"{tag}_coin{k}",))
    if recolorable:                              # pour recolorer() (survol des miniatures de position)
        _ARRONDIS[(str(c), tag)] = (r, ep)
    return tag


_ARRONDIS = {}                                   # (canvas, tag) -> (rayon, épaisseur de bordure)


def recolorer(c, tag, fill, outline=None):
    """Change les couleurs d'une forme d'arrondi() sans recréer ses éléments (les recréer sous la
    souris relancerait sans fin les événements d'entrée et de sortie)."""
    r, ep = _ARRONDIS[(str(c), tag)]
    bord = outline or fill
    c.itemconfigure(f"{tag}_corps", fill=fill)
    c.itemconfigure(f"{tag}_bord", fill=bord)
    for k, img in enumerate(_coins(c, r, fill, bord, ep, c.cget("bg"))):
        c.itemconfigure(f"{tag}_coin{k}", image=img)


# Section de la fenêtre -> titre de la documentation où mène son lien « Aide »
AIDE_SECTIONS = {"Apps à lancer": "Apps", "LED": "LED", "Mode rythme": "Mode rythme", "Voix": "Voix",
                 "Phrase principale": "Phrase principale", "Météo": "Météo",
                 "Emploi du temps": "Emploi du temps", "Mails": "Mails", "Au lancement": "Mails",
                 "Musique": "Musique", "Durée": "Musique", "Micro": "Détection",
                 "Détection des claps": "Calibrer et tester", "Démarrage": "Système",
                 "Écoute et raccourci": "Système", "Désinstallation": "Désinstaller",
                 "Journal": "Journal"}


def ancre(titre):
    """Ancre d'un titre, comme sur GitHub (« Infos : emploi du temps » -> infos--emploi-du-temps)."""
    return re.sub(r"[^\w\- ]", "", titre.strip().lower()).replace(" ", "-")


class VueAide(tk.Frame):
    """DOCUMENTATION.md mise en forme (titres, paragraphes, listes, tableaux, gras, code, liens),
    avec une recherche. Seul ce que la documentation utilise est pris en charge : une seule
    source pour la doc en ligne et l'aide de la fenêtre."""
    EN_LIGNE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)\s]+\)|\*[^*\s][^*]*\*)")

    def __init__(self, parent):
        super().__init__(parent, bg=SURFACE)
        barre = ttk.Frame(self)
        barre.pack(fill="x", pady=(0, 12))
        self.recherche = tk.StringVar()
        champ = ttk.Entry(barre, textvariable=self.recherche, width=34)
        champ.pack(side="left")
        champ.bind("<Return>", lambda e: self.chercher())
        ttk.Button(barre, text="Rechercher", command=self.chercher).pack(side="left", padx=10)
        self.resultat = ttk.Label(barre, style="Discret.TLabel")
        self.resultat.pack(side="left", padx=6)
        cadre = tk.Frame(self, bg=FONCE)
        cadre.pack(fill="both", expand=True)
        t = self.texte = tk.Text(cadre, bg=SURFACE, fg=TEXTE, font=POLICE, relief="flat", bd=0, wrap="word",
                                 padx=22, pady=16, highlightthickness=0, cursor="arrow", spacing1=2, spacing3=2,
                                 selectbackground=BOUTON_SURVOL, insertwidth=0)
        defile = ttk.Scrollbar(cadre, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=defile.set)
        defile.pack(side="right", fill="y", padx=(0, 1), pady=1)
        t.pack(side="left", fill="both", expand=True, padx=(1, 0), pady=1)
        p = POLICE[0]
        t.tag_configure("h1", font=(p, 21, "bold"), spacing3=10)
        t.tag_configure("h2", font=(p, 17, "bold"), spacing1=10, spacing3=8)
        t.tag_configure("h3", font=(p, 14, "bold"), spacing1=16, spacing3=6)
        t.tag_configure("h4", font=(p, 12, "bold"), spacing1=12, spacing3=4, foreground=ACCENT)
        t.tag_configure("gras", font=(p, 12, "bold"))
        t.tag_configure("italique", font=(p, 12, "italic"))
        # Orange seulement pour se repérer : traits entre les sections, petits titres, repère devant
        # chaque réglage, puces et numéros. Le code ne change que de police ; les liens vers un site sont soulignés, ceux du
        # sommaire non (tous orange au survol).
        t.tag_configure("code", font=("Consolas", 12))
        t.tag_configure("lien_web", underline=True)
        t.tag_configure("para", spacing3=8)
        t.tag_configure("puce", lmargin1=14, lmargin2=34, spacing3=4)
        t.tag_configure("terme", spacing1=8)
        t.tag_configure("marque", foreground=ACCENT)
        t.tag_configure("definition", lmargin1=24, lmargin2=24, spacing3=2)
        t.tag_configure("trait", font=(p, 2), spacing1=18, spacing3=12)
        self.traits = []                             # traits orange entre les sections (« --- »)
        t.bind("<Configure>", lambda e: [f.configure(width=max(1, e.width - 48)) for f in self.traits])
        t.tag_configure("trouve", background=BOUTON_SURVOL)
        t.tag_bind("lien", "<Enter>", lambda e: t.configure(cursor="hand2"))
        t.tag_bind("lien", "<Leave>", lambda e: t.configure(cursor="arrow"))
        self.liens, self.ancres = {}, {}
        self.charger()

    # ---- Lecture du Markdown ----
    def charger(self):
        t = self.texte
        chemin = os.path.join(cl.DOSSIER, "DOCUMENTATION.md")
        try:
            with open(chemin, encoding="utf-8") as f:
                lignes = f.read().splitlines()
        except OSError:
            t.insert("end", "Documentation introuvable : DOCUMENTATION.md doit être dans le dossier de Runner, "
                            "à côté des scripts. Elle est aussi en ligne, sur la page GitHub du projet.", "para")
            t.configure(state="disabled")
            return
        i, paragraphe = 0, []

        def finir_paragraphe():
            if paragraphe:
                self.en_ligne(" ".join(paragraphe), ("para",))
                t.insert("end", "\n")
                paragraphe.clear()

        while i < len(lignes):
            l = lignes[i].rstrip()
            titre = re.match(r"^(#{1,4})\s+(.*)", l)
            if not l.strip():
                finir_paragraphe()
            elif titre:
                finir_paragraphe()
                niveau, texte = len(titre.group(1)), titre.group(2)
                t.mark_set("titre:" + ancre(texte), "end-1c")
                t.mark_gravity("titre:" + ancre(texte), "left")
                self.ancres[texte.strip().lower()] = "titre:" + ancre(texte)
                self.en_ligne(texte, (f"h{niveau}",))
                t.insert("end", "\n")
            elif l.strip() == "---":
                finir_paragraphe()
                trait = tk.Frame(t, bg=ACCENT, height=1, width=600)
                self.traits.append(trait)
                t.window_create("end", window=trait)
                t.insert("end", "\n", "trait")
                t.tag_add("trait", "end-3c", "end-1c")      # le trait et son retour à la ligne
            elif l.startswith("|"):
                finir_paragraphe()
                tableau = []
                while i < len(lignes) and lignes[i].startswith("|"):
                    cellules = [c.strip() for c in lignes[i].strip().strip("|").split("|")]
                    if not all(re.fullmatch(r":?-+:?", c) for c in cellules):
                        tableau.append(cellules)
                    i += 1
                self.tableau(tableau)
                continue
            elif re.match(r"^\s*(- |\d+\. )", l):
                finir_paragraphe()
                m = re.match(r"^\s*(- |\d+\. )(.*)", l)
                puce = "•  " if m.group(1) == "- " else m.group(1) + " "
                t.insert("end", puce, ("puce", "marque"))
                self.en_ligne(m.group(2), ("puce",))
                t.insert("end", "\n", "puce")
            else:
                paragraphe.append(l.strip())
            i += 1
        finir_paragraphe()
        t.configure(state="disabled")

    def tableau(self, lignes):
        """Un tableau devient une liste : la 1re colonne en titre, les autres en dessous (avec le
        nom de leur colonne s'il y en a plus de deux) : lisible quelle que soit la largeur."""
        if len(lignes) < 2:
            return
        entete, t = lignes[0], self.texte
        for cellules in lignes[1:]:
            t.insert("end", "›  ", ("terme", "marque", "gras"))      # repère orange, nom en blanc
            self.en_ligne(cellules[0], ("terme",))
            t.insert("end", "\n")
            for nom, valeur in zip(entete[1:], cellules[1:]):
                if len(entete) > 2:
                    t.insert("end", nom + " : ", "definition")
                self.en_ligne(valeur, ("definition",))
                t.insert("end", "\n", "definition")
        t.insert("end", "\n")

    def en_ligne(self, texte, tags):
        """Texte avec **gras**, *italique*, `code` et [liens](adresse)."""
        t = self.texte
        for morceau in self.EN_LIGNE.split(texte):
            if not morceau:
                continue
            if morceau.startswith("**") and morceau.endswith("**") and len(morceau) > 4:
                self.en_ligne(morceau[2:-2], tags + ("gras",))
            elif morceau.startswith("`") and morceau.endswith("`"):
                t.insert("end", morceau[1:-1], tags + ("code",))
            elif morceau.startswith("[") and "](" in morceau:
                libelle, cible = morceau[1:-1].split("](", 1)
                nom = f"lien{len(self.liens)}"
                self.liens[nom] = cible
                t.tag_bind(nom, "<Button-1>", lambda e, c=cible: self.suivre(c))
                t.tag_bind(nom, "<Enter>", lambda e, n=nom: t.tag_configure(n, foreground=ACCENT))
                t.tag_bind(nom, "<Leave>", lambda e, n=nom: t.tag_configure(n, foreground=TEXTE))
                self.en_ligne(libelle, tags + ("lien", nom) + (() if cible.startswith("#") else ("lien_web",)))
            elif morceau.startswith("*") and morceau.endswith("*") and len(morceau) > 2:
                self.en_ligne(morceau[1:-1], tags + ("italique",))
            else:
                t.insert("end", morceau, tags)

    # ---- Navigation ----
    def suivre(self, cible):
        if cible.startswith("#"):                    # lien vers une autre partie de la doc
            self.aller("titre:" + cible[1:])
        elif re.match(r"^https?://", cible):
            webbrowser.open(cible)
        else:                                        # fichier du projet (README.md, PRIVACY.md…)
            chemin = os.path.join(cl.DOSSIER, cible)
            if os.path.exists(chemin):
                os.startfile(chemin)

    def aller(self, marque):
        if marque in self.texte.mark_names():
            self.texte.yview(marque)

    def aller_a(self, titre):
        """Fait défiler jusqu'au titre de la documentation qui porte ce nom."""
        self.aller(self.ancres.get(titre.strip().lower(), ""))

    def chercher(self):
        t, mot = self.texte, self.recherche.get().strip()
        t.tag_remove("trouve", "1.0", "end")
        if not mot:
            self.resultat.configure(text="")
            return
        depart = getattr(self, "_suite", "1.0")
        if getattr(self, "_mot", None) != mot:
            depart, self._mot = "1.0", mot
        pos = t.search(mot, depart, "end", nocase=True) or t.search(mot, "1.0", "end", nocase=True)
        if not pos:
            self.resultat.configure(text="Introuvable")
            return
        fin = f"{pos}+{len(mot)}c"
        t.tag_add("trouve", pos, fin)
        t.see(pos)
        self._suite = fin
        total = len(re.findall(re.escape(mot), t.get("1.0", "end"), re.I))
        self.resultat.configure(text=f"{total} résultat{'s' if total > 1 else ''} · Entrée pour le suivant")


class Carte(tk.Canvas):
    """Section d'une page : rectangle aux coins arrondis, fond SURFACE, bordure fine, titre.
    Les réglages se placent dans .grille (grid). remplir=True : la carte occupe toute la place
    (page Journal) ; sinon sa hauteur suit son contenu."""
    MARGE = (26, 20)

    def __init__(self, parent, titre=None, remplir=False, aide=None):
        super().__init__(parent, bg=PAGE, highlightthickness=0, height=40)
        self.remplir = remplir
        self.interieur = ttk.Frame(self)
        if titre:
            entete = ttk.Frame(self.interieur)
            entete.pack(fill="x", pady=(0, 18))         # espace entre le titre et le contenu
            ttk.Label(entete, text=titre, style="Carte.TLabel").pack(side="left")
            if aide:                                 # lien discret vers le bon passage de l'aide
                lien = tk.Label(entete, text="Aide  ›", bg=SURFACE, fg=DISCRET, font=(POLICE[0], 11),
                                cursor="hand2")
                lien.pack(side="left", anchor="s", padx=(14, 0), pady=(0, 2))   # juste après le titre
                lien.bind("<Button-1>", lambda e: aide())
                lien.bind("<Enter>", lambda e: lien.configure(fg=ACCENT))
                lien.bind("<Leave>", lambda e: lien.configure(fg=DISCRET))
        self.grille = ttk.Frame(self.interieur)
        self.grille.pack(anchor="w", fill="both", expand=remplir)
        self.fenetre = self.create_window(*self.MARGE, window=self.interieur, anchor="nw")
        self.interieur.bind("<Configure>", lambda e: self.dessiner())
        self.bind("<Configure>", lambda e: self.dessiner())

    def dessiner(self):
        w, (mx, my) = self.winfo_width(), self.MARGE
        if self.remplir:
            h = self.winfo_height()
            self.itemconfigure(self.fenetre, width=max(1, w - 2 * mx), height=max(1, h - 2 * my))
        else:
            h = self.interieur.winfo_reqheight() + 2 * my
            if int(float(self.cget("height"))) != h:
                self.configure(height=h)
        self.delete("fond")
        if w > 4 and h > 4:
            arrondi(self, 0, 0, w - 1, h - 1, 18, fill=SURFACE, outline=BORD_CARTE, tags="fond")
            self.tag_lower("fond")


class PageDefilante(ttk.Frame):
    """Page qui défile à la molette quand son contenu dépasse la hauteur de la fenêtre."""

    def __init__(self, parent):
        super().__init__(parent, style="Page.TFrame")
        self.toile = tk.Canvas(self, bg=PAGE, highlightthickness=0)
        self.barre = ttk.Scrollbar(self, orient="vertical", command=self.toile.yview)
        self.toile.configure(yscrollcommand=self.barre.set)
        self.toile.pack(side="left", fill="both", expand=True)
        self.contenu = ttk.Frame(self.toile, style="Page.TFrame", padding=(26, 22, 26, 22))
        self.fenetre = self.toile.create_window(0, 0, window=self.contenu, anchor="nw")
        self.contenu.bind("<Configure>", lambda e: self.maj())
        self.toile.bind("<Configure>", lambda e: self.maj())

    def maj(self):
        largeur, hauteur = self.toile.winfo_width(), self.contenu.winfo_reqheight()
        self.toile.itemconfigure(self.fenetre, width=largeur)
        self.toile.configure(scrollregion=(0, 0, largeur, hauteur))
        trop = hauteur > self.toile.winfo_height() > 1
        if trop and not self.barre.winfo_ismapped():
            self.barre.pack(side="right", fill="y", before=self.toile)
        elif not trop and self.barre.winfo_ismapped():
            self.barre.pack_forget()
            self.toile.yview_moveto(0)

    def defiler(self, e):
        if self.barre.winfo_ismapped():
            self.toile.yview_scroll(-1 if e.delta > 0 else 1, "units")


class Case(tk.Frame):
    """Grande case à cocher dessinée (les cases ttk sont minuscules)."""

    def __init__(self, parent, text, variable):
        super().__init__(parent, bg=SURFACE, cursor="hand2")
        self.var, self.actif = variable, True
        self.c = tk.Canvas(self, width=26, height=26, bg=SURFACE, highlightthickness=0, cursor="hand2")
        self.c.pack(side="left")
        self.etiquette = tk.Label(self, text=text, bg=SURFACE, fg=TEXTE, font=POLICE, cursor="hand2")
        self.etiquette.pack(side="left", padx=(10, 0))
        for w in (self, self.c, self.etiquette):
            w.bind("<Button-1>", lambda e: self.actif and self.var.set(not self.var.get()))
        variable.trace_add("write", lambda *_: self.dessiner())
        self.dessiner()

    def activer(self, actif):
        self.actif = actif
        for w in (self, self.c, self.etiquette):
            w.configure(cursor="hand2" if actif else "")
        self.etiquette.configure(fg=TEXTE if actif else ETEINT)
        self.dessiner()

    def dessiner(self):
        c = self.c
        c.delete("all")
        if self.var.get():
            teinte = ACCENT if self.actif else BORDURE
            arrondi(c, 2, 2, 23, 23, 6, fill=teinte)
            c.create_line(7.5, 13.5, 11.5, 17.5, 18.5, 9, fill=FOND, width=2.6,
                          capstyle="round", joinstyle="round")
        else:
            arrondi(c, 2, 2, 23, 23, 6, fill=CHAMP, outline=BORDURE)


class MenuDeroulant(tk.Frame):
    """Menu déroulant avec bordure dessinée par un cadre d'1 px."""

    def __init__(self, parent, **options):
        super().__init__(parent, bg=FONCE)
        options.setdefault("state", "readonly")
        self.combo = ttk.Combobox(self, **options)
        self.combo.pack(padx=1, pady=1)
        # Après un choix : texte désélectionné et focus rendu à la fenêtre (le champ ne reste pas actif)
        self.combo.bind("<<ComboboxSelected>>", self.apres_choix, add="+")
        try:                                      # fenêtre de la liste : fond sombre, coins non arrondis
            liste = self.combo.tk.call("ttk::combobox::PopdownWindow", self.combo)
            self.combo.tk.call(liste, "configure", "-background", CHAMP)
            self.combo.tk.call("bind", liste, "<Map>", self.register(lambda: sans_coins_arrondis(liste)))
        except tk.TclError:
            pass

    def apres_choix(self, _e=None):
        self.combo.selection_clear()
        self.combo.icursor("end")
        self.winfo_toplevel().focus_set()

    def bind(self, *args, **kw):
        kw.setdefault("add", "+")                 # sans écraser le réglage d'après choix
        return self.combo.bind(*args, **kw)

    def activer(self, actif):
        self.combo.configure(state="readonly" if actif else "disabled")

    def __setitem__(self, cle, valeur):
        self.combo[cle] = valeur


class Bulle(tk.Toplevel):
    """Petite fenêtre flottante au thème, sans barre de titre, une seule à la fois. Clic à côté
    (dans la fenêtre de Runner) = fermer en validant, Échap = fermer sans valider ;
    'a_la_fermeture(valider)' est appelé dans les deux cas.
    Rattachée à la fenêtre principale (toujours devant elle) et sans capture de la souris : la
    fenêtre principale reste utilisable, croix rouge comprise."""
    ouverte = None                                   # la bulle affichée, s'il y en a une

    def __init__(self, ancre, x, y, a_la_fermeture=None):
        if Bulle.ouverte:                             # une seule bulle à la fois
            Bulle.ouverte.fermer(True)
        super().__init__(ancre)
        Bulle.ouverte, self.ancre, self.fermee = self, ancre, False
        self.overrideredirect(True)
        self.transient(ancre.winfo_toplevel())
        self.configure(bg=BORDURE)
        self.corps = tk.Frame(self, bg=CHAMP, padx=16, pady=14)
        self.corps.pack(padx=1, pady=1)
        self.a_la_fermeture = a_la_fermeture
        self.bind("<Escape>", lambda e: self.fermer(False))
        self.geometry(f"+{x}+{y}")
        # Fenêtre principale réduite ou fermée : la bulle part avec elle
        haut = ancre.winfo_toplevel()
        self._suivi = haut.bind("<Unmap>", lambda e: e.widget is haut and self.fermer(True), add="+")

    def montrer(self, focus=None):
        """À appeler une fois le contenu construit : affichée devant tout, avec le clavier."""
        self.update_idletasks()
        sans_coins_arrondis(self)
        self.attributes("-topmost", True)            # devant la fenêtre principale…
        self.lift()
        self.after(150, lambda: self.winfo_exists() and self.attributes("-topmost", False))  # …puis normale
        self.focus_force()
        if focus:
            focus.focus_set()

    def contient(self, widget):
        """Le widget cliqué est-il dans la bulle, ou est-ce celui qui l'a ouverte ?"""
        try:
            chemin = str(widget)
            return any(chemin == str(w) or chemin.startswith(str(w) + ".") for w in (self, self.ancre))
        except tk.TclError:
            return False

    def fermer(self, valider=True):
        if self.fermee:
            return
        self.fermee = True
        if Bulle.ouverte is self:
            Bulle.ouverte = None
        try:
            self.ancre.winfo_toplevel().unbind("<Unmap>", self._suivi)
        except tk.TclError:
            pass
        if self.a_la_fermeture:
            self.a_la_fermeture(valider)
        self.destroy()


class SelecteurCouleur:
    """Sélecteur de couleur au thème de la fenêtre : carré saturation/luminosité, barre de
    teinte, couleurs prédéfinies et code hexadécimal. Entrée/OK/clic à côté = valider, Échap = annuler."""
    L, H, BARRE = 260, 170, 16
    PREDEFINIES = ["#ff0000", "#ff6a00", "#ffc800", "#00ff3c", "#00e5ff", "#0050ff",
                   "#8a2be2", "#ff00b4", "#ffffff", "#ffd29a"]

    def __init__(self, ancre, couleur, valider):
        import numpy as np
        self.np, self.valider = np, valider
        r, g, b = (x / 255 for x in cl.hex_rgb(couleur))
        self.h, self.s, self.v = colorsys.rgb_to_hsv(r, g, b)
        self.haut = haut = Bulle(ancre, ancre.winfo_rootx(), ancre.winfo_rooty() + ancre.winfo_height() + 6,
                                 lambda valider: valider and self.valider(self.couleur()))
        corps = haut.corps

        self.carre = tk.Canvas(corps, width=self.L, height=self.H, bg=CHAMP, highlightthickness=0,
                               cursor="crosshair")
        self.carre.pack()
        self.img_carre = tk.PhotoImage(master=haut, width=self.L, height=self.H)
        self.carre.create_image(0, 0, image=self.img_carre, anchor="nw")
        self.repere = self.carre.create_oval(0, 0, 0, 0, outline="#ffffff", width=2)
        for evt in ("<Button-1>", "<B1-Motion>"):
            self.carre.bind(evt, self.clic_carre)

        self.barre = tk.Canvas(corps, width=self.L, height=self.BARRE, bg=CHAMP, highlightthickness=0,
                               cursor="hand2")
        self.barre.pack(pady=(10, 0))
        self.img_barre = tk.PhotoImage(master=haut, width=self.L, height=self.BARRE)
        teintes = self.vers_hex(np.linspace(0, 1, self.L), 1.0, 1.0)
        ligne = "{" + " ".join(teintes) + "}"
        self.img_barre.put(" ".join([ligne] * self.BARRE))
        self.barre.create_image(0, 0, image=self.img_barre, anchor="nw")
        self.curseur_teinte = self.barre.create_rectangle(0, 0, 0, 0, outline="#ffffff", width=2)
        for evt in ("<Button-1>", "<B1-Motion>"):
            self.barre.bind(evt, self.clic_barre)

        palette = tk.Frame(corps, bg=CHAMP)
        palette.pack(fill="x", pady=(12, 0))
        for c in self.PREDEFINIES:
            p = tk.Canvas(palette, width=22, height=22, bg=CHAMP, highlightthickness=0, cursor="hand2")
            arrondi(p, 1, 1, 21, 21, 6, fill=c, outline=FONCE)
            p.bind("<Button-1>", lambda e, c=c: self.depuis_hex(c))
            p.pack(side="left", padx=(0, 4))

        bas = tk.Frame(corps, bg=CHAMP)
        bas.pack(fill="x", pady=(12, 0))
        self.apercu = tk.Canvas(bas, width=34, height=30, bg=CHAMP, highlightthickness=0)
        self.apercu.pack(side="left")
        self.code = tk.StringVar()
        champ = ttk.Entry(bas, textvariable=self.code, width=9)
        champ.pack(side="left", padx=10)
        champ.bind("<Return>", lambda e: (self.depuis_hex(self.code.get()), haut.fermer(True)))
        champ.bind("<FocusOut>", lambda e: self.depuis_hex(self.code.get()))
        ttk.Button(bas, text="OK", style="BulleAccent.TButton", command=lambda: haut.fermer(True)).pack(side="right")
        self.peindre_carre()
        self.maj()
        haut.montrer()

    def vers_hex(self, h, s, v):
        """Conversion HSV -> '#rrggbb' sur des tableaux numpy (rapide pour toute l'image)."""
        np = self.np
        h, s, v = np.broadcast_arrays(np.asarray(h, float), np.asarray(s, float), np.asarray(v, float))
        i = (h * 6).astype(int) % 6
        f = h * 6 - np.floor(h * 6)
        p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
        r = np.choose(i, [v, q, p, p, t, v])
        g = np.choose(i, [t, v, v, q, p, p])
        b = np.choose(i, [p, p, t, v, v, q])
        rgb = (np.stack([r, g, b], -1) * 255).round().astype(int)
        return ["#%02x%02x%02x" % tuple(x) for x in rgb.reshape(-1, 3)]

    def peindre_carre(self):
        np = self.np
        s = np.linspace(0, 1, self.L)[None, :]
        v = np.linspace(1, 0, self.H)[:, None]
        pixels = np.array(self.vers_hex(self.h, s, v)).reshape(self.H, self.L)
        self.img_carre.put(" ".join("{" + " ".join(ligne) + "}" for ligne in pixels))

    def couleur(self):
        r, g, b = colorsys.hsv_to_rgb(self.h, self.s, self.v)
        return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))

    def maj(self):
        x, y = self.s * self.L, (1 - self.v) * self.H
        self.carre.coords(self.repere, x - 7, y - 7, x + 7, y + 7)
        hx = self.h * self.L
        self.barre.coords(self.curseur_teinte, hx - 3, 1, hx + 3, self.BARRE - 1)
        self.apercu.delete("all")
        arrondi(self.apercu, 1, 1, 33, 29, 7, fill=self.couleur(), outline=FONCE)
        self.code.set(self.couleur())

    def clic_carre(self, e):
        self.s = min(1, max(0, e.x / self.L))
        self.v = min(1, max(0, 1 - e.y / self.H))
        self.maj()

    def clic_barre(self, e):
        self.h = min(0.999, max(0, e.x / self.L))
        self.peindre_carre()
        self.maj()

    def depuis_hex(self, texte):
        texte = texte.strip()
        if not texte.startswith("#"):
            texte = "#" + texte
        if re.fullmatch(r"#[0-9a-fA-F]{6}", texte):
            r, g, b = (x / 255 for x in cl.hex_rgb(texte))
            h, self.s, self.v = colorsys.rgb_to_hsv(r, g, b)
            if self.s > 0:                       # pour un gris, la teinte n'a pas de sens : on la garde
                self.h = h
            self.peindre_carre()
            self.maj()


def se_chevauchent(z1, z2):
    (a0, a1), (b0, b1) = cl.ZONES[z1], cl.ZONES[z2]
    return a0 < b1 - 0.01 and b0 < a1 - 0.01


def dessiner_dispo(c, x, y, w, h, zones, couleur):
    """Dessine un écran miniature découpé selon 'zones' ; couleur(zone) -> (remplissage, contour).
    Renvoie {zone: tag de sa forme}."""
    tags = {}
    for z in zones:
        f0, f1 = cl.ZONES[z]
        x0 = x + f0 * w + (2 if f0 > 0 else 0)
        x1 = x + f1 * w - (2 if f1 < 1 else 0)
        rempli, contour = couleur(z)
        tags[z] = arrondi(c, x0, y, x1, y + h, 5, fill=rempli, outline=contour, width=2, recolorable=True)
    return tags


class SelecteurZone:
    """Miniature de la position choisie ; au clic, menu des dispositions façon Windows 11.
    Les emplacements déjà pris par une autre appli sur le même écran sont grisés."""

    def __init__(self, parent, zone, ecran, zones_prises):
        self.zone, self.ecran, self.zones_prises = zone, ecran, zones_prises
        self.c = tk.Canvas(parent, width=70, height=40, bg=SURFACE, highlightthickness=0, cursor="hand2")
        self.c.bind("<Button-1>", lambda e: self.ouvrir())
        zone.trace_add("write", lambda *_: self.dessiner())
        self.dessiner()

    def grid(self, **kw):
        self.c.grid(**kw)

    def dessiner(self):
        self.c.delete("all")
        arrondi(self.c, 1, 1, 69, 39, 6, fill=CHAMP, outline=FONCE)
        dessiner_dispo(self.c, 6, 6, 58, 28, [self.zone.get()], lambda z: (ACCENT, ACCENT))

    def ouvrir(self):
        prises = self.zones_prises()
        haut = Bulle(self.c, self.c.winfo_rootx(), self.c.winfo_rooty() + 46)
        cadre = haut.corps
        tk.Label(cadre, text=f"Position sur l'écran {self.ecran.get()}", bg=CHAMP, fg=DISCRET,
                 font=(POLICE[0], 11)).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 9))

        def etat(z):
            if any(se_chevauchent(z, p) for p in prises):
                return SURFACE, SURFACE                           # pris : grisé
            return (ACCENT, ACCENT) if z == self.zone.get() else (BORDURE, BORDURE)

        for i, dispo in enumerate(cl.DISPOSITIONS):
            cv = tk.Canvas(cadre, width=132, height=82, bg=CHAMP, highlightthickness=0)
            cv.grid(row=1 + i // 3, column=i % 3, padx=7, pady=7)
            formes = dessiner_dispo(cv, 4, 4, 124, 74, dispo, etat)
            for z, tag in formes.items():
                if any(se_chevauchent(z, p) for p in prises):
                    continue
                cv.tag_bind(tag, "<Enter>", lambda e, cv=cv, t=tag: (
                    recolorer(cv, t, "#e08a6d"), cv.configure(cursor="hand2")))
                cv.tag_bind(tag, "<Leave>", lambda e, cv=cv, t=tag, z=z: (
                    recolorer(cv, t, *etat(z)), cv.configure(cursor="")))
                cv.tag_bind(tag, "<Button-1>", lambda e, z=z: haut.after_idle(lambda: (self.zone.set(z), haut.fermer())))
        haut.montrer()


def nom_app(exe):
    for nom, pat in CONNUES.items():
        if exe == pat or cl.chemin(exe) == cl.chemin(pat):
            return nom
    return os.path.splitext(os.path.basename(exe))[0] if exe else ""


def nombre(var, defaut=0.0):
    try:
        return float(var.get())
    except (tk.TclError, ValueError):
        return defaut


def en_fond(fonction):
    """Exécute une fonction de test sans bloquer la fenêtre."""
    threading.Thread(target=fonction, daemon=True).start()


def domaine(url):
    nom = urllib.parse.urlparse(url).netloc or url
    return nom[4:] if nom.startswith("www.") else nom


def normaliser_url(url):
    url = url.strip().replace(" ", "")
    if url and not url.startswith("-") and not re.match(r"^[a-zA-Z][\w+.-]*://", url):
        url = "https://" + url
    return url


class EditeurOnglets:
    """Case « Arguments » d'un navigateur : résumé des onglets ; au clic, éditeur une ligne par onglet."""

    def __init__(self, parent, args):
        self.args = args
        self.cadre = tk.Frame(parent, bg=FONCE)
        self.etiquette = tk.Label(self.cadre, bg=CHAMP, fg=TEXTE, font=POLICE, anchor="w", width=38,
                                  padx=10, pady=5, cursor="hand2")
        self.etiquette.pack(padx=1, pady=1)
        self.etiquette.bind("<Button-1>", lambda e: self.ouvrir())
        args.trace_add("write", lambda *_: self.resumer())
        self.resumer()

    def urls(self):
        return self.args.get().split()

    def resumer(self):
        urls = self.urls()
        if urls:
            texte = f"{len(urls)} onglet{'s' if len(urls) > 1 else ''} : " + ", ".join(map(domaine, urls))
        else:
            texte = "Nouvelle fenêtre vide"
        self.etiquette.configure(text=texte if len(texte) <= 42 else texte[:41] + "…")

    def ouvrir(self):
        champs = [tk.StringVar(value=u) for u in self.urls()] or [tk.StringVar()]

        def enregistrer(_valider):                # Échap comme clic à côté : on garde la saisie
            self.args.set(" ".join(normaliser_url(v.get()) for v in champs if v.get().strip()))
            self.cadre.configure(bg=FONCE)

        haut = Bulle(self.cadre, self.cadre.winfo_rootx(),
                     self.cadre.winfo_rooty() + self.cadre.winfo_height() + 4, enregistrer)
        corps = haut.corps
        tk.Label(corps, text="Onglets de la fenêtre", bg=CHAMP, fg=DISCRET,
                 font=(POLICE[0], 11)).pack(anchor="w", pady=(0, 8))
        liste = tk.Frame(corps, bg=CHAMP)
        liste.pack(fill="x")

        def construire():
            for w in liste.winfo_children():
                w.destroy()
            dernier = None
            for i, v in enumerate(champs):
                dernier = ttk.Entry(liste, textvariable=v, width=46)
                dernier.grid(row=i, column=0, pady=4)
                dernier.bind("<Return>", lambda e: haut.fermer())
                BoutonIcone(liste, "croix", lambda v=v: (champs.remove(v), construire()), sur=CHAMP).grid(
                    row=i, column=1, padx=(8, 0))
            return dernier

        def ajouter():
            champs.append(tk.StringVar())
            construire().focus_set()

        boutons = tk.Frame(corps, bg=CHAMP)
        boutons.pack(fill="x", pady=(12, 0))
        ttk.Button(boutons, text="+ Ajouter un onglet", style="Bulle.TButton", command=ajouter).pack(side="left")
        ttk.Button(boutons, text="OK", style="BulleAccent.TButton", command=haut.fermer).pack(side="right")
        haut.montrer(construire())


class LigneApp:
    """Une ligne du tableau des apps."""

    def __init__(self, parent, rang, app, supprimer, zones_prises):
        self.exe = app.get("exe", "")
        self.nom = tk.StringVar(value=nom_app(self.exe))
        self.args = tk.StringVar(value=app.get("args", ""))
        self.ecran = tk.StringVar(value=app.get("ecran", "principal"))
        self.zone = tk.StringVar(value=app.get("zone", "plein"))

        menu = MenuDeroulant(parent, textvariable=self.nom, state="readonly", width=16,
                            values=list(CONNUES) + [AUTRE])
        menu.bind("<<ComboboxSelected>>", self.choisir)
        self.champ = ttk.Entry(parent, textvariable=self.args, width=40)
        self.champ.bind("<FocusOut>", self.verifier_args)
        self.onglets = EditeurOnglets(parent, self.args)
        ecran = MenuDeroulant(parent, textvariable=self.ecran, values=cl.ECRANS, state="readonly", width=12)
        position = SelecteurZone(parent, self.zone, self.ecran, lambda: zones_prises(self))
        bouton = BoutonIcone(parent, "croix", lambda: supprimer(self))
        self.widgets = [menu, self.champ, ecran, position.c, bouton]
        for col, w in enumerate(self.widgets):
            w.grid(row=rang, column=col, padx=(0, 34), pady=14, sticky="w")
        self.onglets.cadre.grid(row=rang, column=1, padx=(0, 34), pady=14, sticky="w")
        self.widgets.append(self.onglets.cadre)
        self.adapter()

    def navigateur(self):
        exe = cl.chemin(self.exe) or self.exe.split("|")[0]
        return os.path.basename(exe).lower() in cl.NAVIGATEURS

    def adapter(self):
        """Navigateur : éditeur d'onglets ; autre appli : champ d'arguments libre."""
        if self.navigateur():
            self.champ.grid_remove()
            self.onglets.cadre.grid()
        else:
            self.onglets.cadre.grid_remove()
            self.champ.grid()

    def detruire(self):
        for w in self.widgets:
            w.destroy()

    def choisir(self, _):
        if self.nom.get() == AUTRE:
            f = filedialog.askopenfilename(title="Choisir un programme",
                                           filetypes=[("Programmes", "*.exe")])
            if f:
                self.exe = os.path.normpath(f)
            self.nom.set(nom_app(self.exe))
        else:
            self.exe = CONNUES[self.nom.get()]
        self.adapter()

    def verifier_args(self, _=None):
        """Un chemin de .exe collé dans « Arguments » devient le programme de la ligne."""
        texte = self.args.get().strip().strip('"')
        if texte.lower().endswith(".exe"):
            self.exe = os.path.normpath(texte)
            self.nom.set(nom_app(self.exe))
            self.args.set("")
            self.adapter()

    def valeur(self):
        self.verifier_args()
        return {"exe": self.exe, "args": self.args.get().strip(),
                "ecran": self.ecran.get(), "zone": self.zone.get()}



# Gmail en IMAP avec un mot de passe d'application (la connexion Google, plus complexe, est mise de
# côté dans connexion_google_sauvegarde.py pour une future version)
COMPTES_TYPES = {"Gmail": {"nom": "Gmail", "serveur": "imap.gmail.com", "webmail": "https://mail.google.com"}}
PAGE_MDP_APPLICATION = "https://myaccount.google.com/apppasswords"


def est_gmail_imap(serveur):
    return serveur.strip().lower() == "imap.gmail.com"


class LigneCompte:
    """Une ligne du tableau des comptes mail (IMAP ; Gmail avec un mot de passe d'application).
    Le mot de passe se valide avec Entrée ou « Connecter » : Runner essaie la connexion tout de
    suite, et seulement si elle marche, le garde dans Windows et affiche « Déconnecter ».
    L'état de la connexion s'affiche au bout de la ligne."""

    def __init__(self, parent, rang, compte, supprimer, fenetre):
        self.fenetre = fenetre
        self.nom = tk.StringVar(value=compte.get("nom", ""))
        self.adresse = tk.StringVar(value=compte.get("adresse", ""))
        self.serveur = tk.StringVar(value=compte.get("serveur", ""))
        self.webmail = tk.StringVar(value=compte.get("webmail", ""))
        self.mdp = tk.StringVar()
        acces = ttk.Frame(parent)
        self.champ_mdp = ttk.Entry(acces, textvariable=self.mdp, width=24, show="•")
        self.champ_mdp.bind("<Return>", lambda e: self.connecter())
        self.bouton_connecter = ttk.Button(acces, text="Connecter", command=self.connecter)
        self.bouton_oubli = ttk.Button(acces, text="Déconnecter", command=self.deconnexion_imap)
        # Gmail : lien vers la page Google qui crée le mot de passe d'application
        self.lien_mdp = tk.Label(acces, text="Créer ›", bg=SURFACE, fg=DISCRET, font=(POLICE[0], 11),
                                 cursor="hand2")
        self.lien_mdp.bind("<Button-1>", lambda e: webbrowser.open(PAGE_MDP_APPLICATION))
        self.lien_mdp.bind("<Enter>", lambda e: self.lien_mdp.configure(fg=ACCENT))
        self.lien_mdp.bind("<Leave>", lambda e: self.lien_mdp.configure(fg=DISCRET))
        # État de la connexion : sous la ligne (au bout, il pouvait sortir de la section et rester invisible)
        self.etat = tk.Label(parent, text="", bg=SURFACE, fg=DISCRET, font=(POLICE[0], 11), anchor="w")
        self.serveur.trace_add("write", lambda *_: self.etat_mdp())
        self.adresse.trace_add("write", lambda *_: self.fenetre.after_idle(self.fenetre.verifier_doublons))
        self.etat_mdp()
        self.widgets = [ttk.Entry(parent, textvariable=self.nom, width=9),
                        ttk.Entry(parent, textvariable=self.adresse, width=26),
                        ttk.Entry(parent, textvariable=self.serveur, width=18), acces,
                        ttk.Entry(parent, textvariable=self.webmail, width=24),
                        BoutonIcone(parent, "croix", lambda: supprimer(self))]
        for col, w in enumerate(self.widgets):
            w.grid(row=2 * rang - 1, column=col, padx=(0, 24), pady=(9, 0), sticky="w")
        # sous les colonnes Adresse à Mot de passe ; invisible (et sans place) tant qu'il est vide
        self.etat.grid(row=2 * rang, column=1, columnspan=4, sticky="w", pady=(2, 0))
        self.etat.grid_remove()
        self.widgets.append(self.etat)

    def etat_mdp(self):
        """Mot de passe enregistré : bouton « Déconnecter » ; sinon, le champ et « Connecter »."""
        try:
            garde = bool(self.adresse.get().strip()) and cl.lire_mot_de_passe(self.adresse.get()) is not None
        except Exception:
            garde = False
        for w in (self.champ_mdp, self.bouton_connecter, self.bouton_oubli, self.lien_mdp):
            w.pack_forget()
        if garde:
            self.bouton_oubli.pack(side="left")
            return
        self.champ_mdp.pack(side="left")
        self.bouton_connecter.pack(side="left", padx=(8, 0))
        if est_gmail_imap(self.serveur.get()):
            self.lien_mdp.pack(side="left", padx=(10, 0))

    def montrer_etat(self, texte, ok=None):
        """État sous la ligne (vert : connecté ; jaune : problème), repris en bas de la fenêtre."""
        couleur = DISCRET if ok is None else ("#8fbf7a" if ok else "#e0b35a")
        self.etat.configure(text=texte, fg=couleur)
        if texte:
            self.etat.grid()
            nom = self.nom.get().strip() or self.adresse.get().strip() or "Compte mail"
            self.fenetre.status.set(f"{nom} : {texte}")
        else:
            self.etat.grid_remove()

    def connecter(self):
        """Essaie le mot de passe tapé ; s'il marche, il est gardé dans Windows."""
        compte, mdp = self.valeur(), self.mdp.get()
        if est_gmail_imap(compte.get("serveur", "")):
            mdp = mdp.replace(" ", "")                   # Google l'affiche en 4 groupes de 4 lettres
        manque = [nom for nom, v in (("l'adresse", compte["adresse"]), ("le serveur IMAP", compte.get("serveur")))
                  if not v]
        if manque:
            self.montrer_etat(f"remplis d'abord {' et '.join(manque)}", False)
            return
        if "@" not in compte["adresse"]:
            self.montrer_etat("l'adresse mail doit contenir un @", False)
            return
        if self.fenetre.adresse_en_double(self):
            self.montrer_etat("adresse déjà utilisée par un autre compte", False)
            return
        if not mdp:
            self.montrer_etat("tape le mot de passe", False)
            return
        self.montrer_etat("connexion…")
        self.champ_mdp.state(["disabled"])
        self.bouton_connecter.state(["disabled"])

        def essayer():
            try:
                b = cl.lire_boite(compte, mdp)
                cl.enregistrer_mot_de_passe(compte["adresse"], mdp)
                cl._mails["t"] = 0                       # les prochains tests relisent la boîte
                resultat = (True, f"✓ connecté · {b['nouveaux']} nouveaux")
            except Exception as e:
                texte = str(e) or type(e).__name__
                resultat = (False, texte if len(texte) <= 110 else texte[:109] + "…")
            self.fenetre.after(0, fin, *resultat)

        def fin(ok, texte):
            self.champ_mdp.state(["!disabled"])
            self.bouton_connecter.state(["!disabled"])
            if ok:
                self.mdp.set("")
                self.etat_mdp()
            self.montrer_etat(texte, ok)
        en_fond(essayer)

    def deconnexion_imap(self):
        adresse = self.adresse.get().strip()
        if messagebox.askyesno("Déconnecter", f"Effacer le mot de passe de {adresse} ? Runner ne lira plus "
                                              "cette boîte tant qu'un nouveau mot de passe n'est pas enregistré."):
            try:
                cl.oublier_mot_de_passe(adresse)
            except Exception as e:
                cl.print(f"Effacement du mot de passe de {adresse} impossible : {e}")
            self.etat_mdp()
            self.montrer_etat("déconnecté")

    def valeur(self):
        """Réglages du compte tels qu'enregistrés dans config.json (jamais le mot de passe)."""
        return {"nom": self.nom.get().strip(), "adresse": self.adresse.get().strip(),
                "serveur": self.serveur.get().strip(), "webmail": normaliser_url(self.webmail.get()),
                "actif": True}

    def detruire(self):
        for w in self.widgets:
            w.destroy()


class Calibrage(tk.Toplevel):
    """Calibrage guidé : 5 doubles claps, puis 8 s de parole ; Runner calcule des seuils qui gardent
    les claps et rejettent la voix. Le Runner en arrière-plan est en pause pendant ce temps."""
    PHRASE = ("« Bonjour Runner, je teste la détection des claps. Aujourd'hui j'ai cours à huit heures, "
              "puis je travaille sur mon projet. » Tu peux aussi tousser ou poser un objet sur le bureau.")

    def __init__(self, fenetre):
        super().__init__(fenetre)
        self.fenetre = fenetre
        self.title("Calibrage de la détection")
        icone_nette(self)
        self.configure(bg=SURFACE)
        self.resizable(False, False)
        self.transient(fenetre)
        self.corps = tk.Frame(self, bg=SURFACE, padx=34, pady=28)
        self.corps.pack()
        self.titre = tk.Label(self.corps, bg=SURFACE, fg=TEXTE, font=(POLICE[0], 16), justify="left")
        self.titre.pack(anchor="w")
        self.texte = tk.Label(self.corps, bg=SURFACE, fg=DISCRET, font=POLICE, justify="left", wraplength=620)
        self.texte.pack(anchor="w", pady=(10, 14))
        self.barre = tk.Canvas(self.corps, width=620, height=10, bg=SURFACE, highlightthickness=0)
        self.barre.pack(anchor="w")
        self.boutons = tk.Frame(self.corps, bg=SURFACE)
        self.boutons.pack(anchor="e", pady=(22, 0))
        self.sons_claps = None
        self.protocol("WM_DELETE_WINDOW", self.fermer)
        self.geometry(f"+{fenetre.winfo_rootx() + 160}+{fenetre.winfo_rooty() + 140}")
        barre_titre_sombre(self)
        mettre_devant(self)          # sans capture de la souris : la fenêtre principale reste utilisable
        cl.mettre_les_autres_en_pause()
        self.accueil()

    def ecran(self, titre, texte, boutons):
        self.titre.configure(text=titre)
        self.texte.configure(text=texte)
        self.progression(0)
        for w in self.boutons.winfo_children():
            w.destroy()
        for texte_bouton, commande, accent in boutons:
            ttk.Button(self.boutons, text=texte_bouton, command=commande,
                       style="Accent.TButton" if accent else "TButton").pack(side="left", padx=(8, 0))

    def progression(self, p):
        self.barre.delete("all")
        arrondi(self.barre, 1, 1, 619, 9, 4, fill=CHAMP, outline=CHAMP)
        if p > 0:
            arrondi(self.barre, 1, 1, max(12, 618 * p), 9, 4, fill=ACCENT, outline=ACCENT)

    def accueil(self):
        self.ecran("Calibrer la détection des claps",
                   "Runner va régler la détection pour ton micro, ta pièce et ta façon de taper :\n"
                   f"1.  fais {cl.CLAPS_CALIBRAGE // 2} doubles claps, comme pour lancer Runner, avec 2 secondes "
                   "entre chacun ;\n"
                   "2.  parle normalement pendant 8 secondes.\n\n"
                   "Mets-toi à l'endroit d'où tu tapes d'habitude. Le Runner en arrière-plan est en pause "
                   "pendant le calibrage.",
                   [("Annuler", self.fermer, False), ("Commencer", self.etape_claps, True)])

    def enregistrer(self, duree, titre, texte, suite):
        """Compte à rebours + enregistrement dans un fil secondaire, puis suite(sons)."""
        self.ecran(titre, texte, [("Annuler", self.fermer, False)])
        debut, res = time.time(), {}

        def fil():
            try:
                res["sons"] = cl.sons_forts(cl.enregistrer_micro(duree))
            except Exception as e:
                res["erreur"] = e

        threading.Thread(target=fil, daemon=True).start()

        def suivre():
            if not self.winfo_exists():
                return
            if "sons" in res or "erreur" in res:
                if "erreur" in res:
                    self.ecran("Micro indisponible", f"{res['erreur']}", [("Fermer", self.fermer, True)])
                else:
                    suite(res["sons"])
                return
            ecoule = time.time() - debut
            self.progression(min(1, ecoule / duree))
            self.titre.configure(text=f"{titre}   {max(0, duree - ecoule):.0f} s")
            self.after(100, suivre)
        suivre()

    def etape_claps(self):
        self.fenetre.reglages_actuels()                  # micro choisi dans la fenêtre
        self.enregistrer(14, f"Fais {cl.CLAPS_CALIBRAGE // 2} doubles claps", "Comme pour lancer Runner, avec environ 2 secondes "
                         "entre chaque double clap.", self.apres_claps)

    def apres_claps(self, sons):
        """Étape 1 finie : assez de claps entendus ? Sinon on propose de recommencer."""
        plus_fort = max((s["vol"] for s in sons), default=0)
        n = min(cl.CLAPS_CALIBRAGE, sum(s["vol"] >= 0.3 * plus_fort for s in sons) if sons else 0)
        if n < 3:
            self.ecran("Pas assez de claps entendus",
                       f"Runner n'a entendu que {n} clap(s) sur {cl.CLAPS_CALIBRAGE}. Vérifie le micro choisi "
                       "(page Détection), rapproche-toi ou tape un peu plus fort.",
                       [("Annuler", self.fermer, False), ("Recommencer", self.etape_claps, True)])
            return
        self.sons_claps = sons
        self.ecran(f"{n} claps entendus sur {cl.CLAPS_CALIBRAGE}" + (" ✓" if n == cl.CLAPS_CALIBRAGE else ""), "Maintenant, parle normalement pendant 8 secondes. Par exemple :\n\n"
                   + self.PHRASE, [("Annuler", self.fermer, False), ("Je suis prêt", self.etape_parole, True)])

    def etape_parole(self):
        self.enregistrer(8, "Parle normalement", self.PHRASE, self.resultat)

    def resultat(self, sons_parole):
        """Étape 2 finie : seuils calculés et taux de reconnaissance affichés avant de les appliquer."""
        try:
            reglages, ok, n, doubles, n_doubles, faux, total = cl.calibrer(self.sons_claps, sons_parole)
        except ValueError as e:
            self.ecran("Calibrage impossible", str(e), [("Annuler", self.fermer, False),
                                                         ("Recommencer", self.etape_claps, True)])
            return
        self.reglages = reglages
        noms = {"attaque_min": "Attaque min", "decroissance_max": "Décroissance max",
                "brillance_min": "Brillance min", "fond_min": "Au-dessus du bruit de fond",
                "seuil_min": "Volume minimum"}
        lignes = [f"{noms[k]} :  {self.fenetre.det[k].get():g}  →  {v:g}" for k, v in reglages.items()]
        bilan = (f"Doubles claps reconnus : {doubles} sur {n_doubles}   (claps : {ok} sur {n}).\n"
                 f"Sons de ta voix pris pour un clap : {faux} sur {total}.")
        if faux or doubles < n_doubles:
            bilan += ("\n\nLe résultat n'est pas parfait : parle un peu plus loin du micro, tape plus fort ou "
                      "plus près, puis recommence.")
        self.ecran("Résultat du calibrage", bilan + "\n\n" + "\n".join(lignes),
                   [("Annuler", self.fermer, False), ("Recommencer", self.etape_claps, False),
                    ("Appliquer", self.appliquer, True)])

    def appliquer(self):
        for k, v in self.reglages.items():
            self.fenetre.det[k].set(v)
        self.fenetre.status.set("Calibrage appliqué : pense à enregistrer")
        cl.print(f"Calibrage appliqué : {self.reglages}")
        self.fermer()

    def fermer(self):
        cl.reprendre_les_autres()
        self.destroy()


JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]


class Recap(tk.Tk):
    """Fenêtre de récap au lancement : cours du jour et derniers mails non lus."""

    def __init__(self, fichier):
        super().__init__()
        from datetime import datetime
        with open(fichier, encoding="utf-8") as f:
            d = json.load(f)
        appliquer_theme(self)
        self.configure(bg=SURFACE)
        self.title("Runner — aujourd'hui")
        icone_nette(self)
        self.attributes("-topmost", True)
        self.bind("<Escape>", lambda e: self.destroy())
        LARGEUR = 660                                 # assez large pour aérer les lignes à deux éléments
        c = tk.Frame(self, bg=SURFACE, padx=32, pady=24)
        c.pack(fill="both", expand=True)
        maintenant = datetime.now()
        tk.Label(c, text=f"{JOURS[maintenant.weekday()].capitalize()} {maintenant.day} {MOIS[maintenant.month - 1]}",
                 bg=SURFACE, fg=TEXTE, font=(POLICE[0], 17)).pack(anchor="w")

        def section(titre):
            tk.Label(c, text=titre.upper(), bg=SURFACE, fg=DISCRET, font=(POLICE[0], 10, "bold")).pack(
                anchor="w", pady=(18, 6))

        def ligne(texte, couleur=TEXTE, gras=False):
            tk.Label(c, text=texte, bg=SURFACE, fg=couleur, font=(POLICE[0], 12, "bold" if gras else "normal"),
                     justify="left", wraplength=LARGEUR - 70).pack(anchor="w", pady=1)

        if d.get("agenda"):
            section("Cours")
            if not d["cours"]:
                ligne("Plus de cours aujourd'hui", DISCRET)
            for debut, fin, titre, lieu in d["cours"]:            # horaire et cours à gauche, salle à droite
                debut, fin = datetime.fromisoformat(debut), datetime.fromisoformat(fin)
                rang = tk.Frame(c, bg=SURFACE)
                rang.pack(anchor="w", fill="x", pady=2)
                tk.Label(rang, text=f"{debut:%H:%M} – {fin:%H:%M}", bg=SURFACE, fg=DISCRET,
                         font=(POLICE[0], 12)).pack(side="left")
                tk.Label(rang, text=titre, bg=SURFACE, fg=TEXTE, font=(POLICE[0], 12)).pack(side="left", padx=(18, 0))
                if lieu:
                    tk.Label(rang, text=lieu, bg=SURFACE, fg=DISCRET, font=(POLICE[0], 12)).pack(side="right", padx=(24, 0))
        if d.get("mails"):
            section("Nouveaux mails")
            for nom, boite in d["mails"].items():
                haut = tk.Frame(c, bg=SURFACE)
                haut.pack(anchor="w", fill="x", pady=(6, 2))
                if isinstance(boite, dict):
                    tk.Label(haut, text=f"{nom}  ·  {boite.get('nouveaux', 0)} nouveau"
                                        f"{'x' if boite.get('nouveaux', 0) > 1 else ''}",
                             bg=SURFACE, fg=TEXTE, font=(POLICE[0], 12, "bold")).pack(side="left")
                    tk.Label(haut, text=f"{boite['non_lus']:,} non lus".replace(",", " "), bg=SURFACE,
                             fg=DISCRET, font=(POLICE[0], 11)).pack(side="left", padx=(16, 0))
                else:
                    tk.Label(haut, text=f"{nom}  ·  indisponible", bg=SURFACE, fg="#e0b35a",
                             font=(POLICE[0], 12, "bold")).pack(side="left")
                url = d.get("webmails", {}).get(nom)
                if url:
                    ttk.Button(haut, text="Ouvrir", command=lambda u=url: os.startfile(u)).pack(side="right", padx=(32, 0))
                if isinstance(boite, dict):
                    for expediteur, objet in boite["derniers"]:
                        texte = f"{expediteur} — {objet}"
                        ligne(texte if len(texte) <= 80 else texte[:79] + "…", DISCRET)
                else:
                    ligne(boite, DISCRET)
        self.update_idletasks()
        largeur = max(LARGEUR, self.winfo_reqwidth())
        self.geometry(f"{largeur}x{self.winfo_reqheight()}+{self.winfo_screenwidth() - largeur - 40}+40")
        barre_titre_sombre(self)


class ModeReglage(tk.Toplevel):
    """Test de la détection : chaque son fort entendu s'affiche avec ses mesures, en vert ce qui
    passe et en rouge ce qui fait refuser le son. Les doubles claps sont signalés, mais RIEN n'est
    lancé. Les curseurs de la page Détection s'appliquent en direct ; le Runner en arrière-plan
    est en pause pendant ce temps."""
    COLONNES = [("t", "Instant", "{:.1f} s", None), ("vol", "Volume", "{:.3f}", "seuil_min"),
                ("fond", "Bruit de fond", "× {:.0f}", "fond_min"), ("attaque", "Attaque", "{:.1f}", "attaque_min"),
                ("decroissance", "Décroissance", "{:.2f}", "decroissance_max"),
                ("brillance", "Brillance", "{:.2f}", "brillance_min")]
    LIGNES_MAX = 12
    VERT, ROUGE = "#8fbf7a", "#e07a6a"

    def __init__(self, fenetre):
        super().__init__(fenetre)
        self.fenetre = fenetre
        self.title("Mode réglage de la détection")
        icone_nette(self)
        self.configure(bg=SURFACE)
        self.transient(fenetre)
        self.protocol("WM_DELETE_WINDOW", self.fermer)
        c = tk.Frame(self, bg=SURFACE, padx=30, pady=24)
        c.pack(fill="both", expand=True)
        tk.Label(c, text="Tape dans tes mains, parle, fais du bruit…", bg=SURFACE, fg=TEXTE,
                 font=(POLICE[0], 16)).pack(anchor="w")
        tk.Label(c, text="Chaque son fort s'affiche : en vert ce qui passe, en rouge ce qui fait refuser le son. "
                         "Rien n'est lancé. Les curseurs de la page Détection s'appliquent en direct.",
                 bg=SURFACE, fg=DISCRET, font=POLICE, justify="left", wraplength=760).pack(anchor="w", pady=(8, 14))
        haut = tk.Frame(c, bg=SURFACE)
        haut.pack(fill="x")
        self.compteurs = tk.Label(haut, bg=SURFACE, fg=DISCRET, font=POLICE)
        self.compteurs.pack(side="left")
        self.bandeau = tk.Label(haut, text="", bg=SURFACE, fg=ACCENT, font=(POLICE[0], 14, "bold"))
        self.bandeau.pack(side="right")
        self.tableau = tk.Frame(c, bg=SURFACE)
        self.tableau.pack(fill="x", pady=(14, 0))
        for col, (_, titre, _, _) in enumerate(self.COLONNES + [(None, "Verdict", None, None)]):
            tk.Label(self.tableau, text=titre, bg=SURFACE, fg=DISCRET, font=(POLICE[0], 11, "bold"),
                     anchor="w").grid(row=0, column=col, sticky="w", padx=(0, 26), pady=(0, 6))
        self.lignes = []
        bas = tk.Frame(c, bg=SURFACE)
        bas.pack(fill="x", pady=(18, 0))
        ttk.Button(bas, text="Effacer", command=self.effacer).pack(side="left")
        ttk.Button(bas, text="Fermer", style="Accent.TButton", command=self.fermer).pack(side="right")

        self.nb = {"claps": 0, "doubles": 0, "refus": 0}
        self.dernier_affiche = -1.0
        self.file, self.stop = queue.Queue(), threading.Event()
        self.lire_seuils()
        self.maj_compteurs()
        self.geometry(f"+{fenetre.winfo_rootx() + 120}+{fenetre.winfo_rooty() + 100}")
        barre_titre_sombre(self)
        mettre_devant(self)
        fenetre.reglages_actuels()                       # micro choisi dans la fenêtre
        cl.mettre_les_autres_en_pause()
        threading.Thread(target=self.ecouter, daemon=True).start()
        self.suivre()

    def lire_seuils(self):
        """Réglages actuels des curseurs (lus ici, dans le fil de la fenêtre : Tk ne se lit pas
        depuis le fil d'écoute)."""
        self.seuils = {k: v.get() for k, v in self.fenetre.det.items()}

    def ecouter(self):
        try:
            for son in cl.sons_au_micro(lambda: self.seuils):
                if self.stop.is_set():
                    return
                if son:
                    self.file.put(son)
            self.file.put({"erreur": "Le micro ne renvoie plus de son (débranché ?)."})
        except Exception as e:
            self.file.put({"erreur": f"Micro indisponible : {e}"})

    def suivre(self):
        if self.stop.is_set() or not self.winfo_exists():
            return
        self.lire_seuils()
        while not self.file.empty():
            self.afficher(self.file.get())
        self.after(50, self.suivre)

    def afficher(self, son):
        if "erreur" in son:
            self.bandeau.configure(text=son["erreur"], fg="#e0b35a")
            return
        if son["ok"]:
            self.nb["claps"] += 1
        else:
            self.nb["refus"] += 1
            if son["t"] - self.dernier_affiche < 0.15:   # la parole fait plusieurs pics par syllabe
                self.maj_compteurs()
                return
        self.dernier_affiche = son["t"]
        if son["double"]:
            self.nb["doubles"] += 1
            self.bandeau.configure(text="Double clap détecté ✓", fg=ACCENT)
            self.after(1800, lambda n=self.nb["doubles"]: self.nb["doubles"] == n and self.bandeau.configure(text=""))
        self.maj_compteurs()
        cellules = []
        for cle, _, forme, critere in self.COLONNES:
            couleur = TEXTE if critere is None else (self.ROUGE if critere in son["refus"] else self.VERT)
            cellules.append(tk.Label(self.tableau, text=forme.format(son[cle]), bg=SURFACE, fg=couleur,
                                     font=POLICE, anchor="w"))
        verdict = "Double clap" if son["double"] else ("Clap" if son["ok"] else "Refusé")
        cellules.append(tk.Label(self.tableau, text=verdict, bg=SURFACE, font=(POLICE[0], 12, "bold"),
                                 fg=ACCENT if son["double"] else (self.VERT if son["ok"] else DISCRET), anchor="w"))
        self.lignes.insert(0, cellules)                   # la plus récente en haut
        for w in self.lignes[self.LIGNES_MAX:]:
            for cellule in w:
                cellule.destroy()
        del self.lignes[self.LIGNES_MAX:]
        for rang, ligne in enumerate(self.lignes, start=1):
            for col, cellule in enumerate(ligne):
                cellule.grid(row=rang, column=col, sticky="w", padx=(0, 26), pady=2)

    def maj_compteurs(self):
        self.compteurs.configure(text=f"Claps acceptés : {self.nb['claps']}     Doubles claps : {self.nb['doubles']}"
                                      f"     Sons refusés : {self.nb['refus']}")

    def effacer(self):
        for ligne in self.lignes:
            for cellule in ligne:
                cellule.destroy()
        self.lignes.clear()
        self.nb = dict.fromkeys(self.nb, 0)
        self.bandeau.configure(text="")
        self.maj_compteurs()

    def fermer(self):
        self.stop.set()
        cl.reprendre_les_autres()
        self.destroy()


class Fenetre(tk.Tk):
    """Fenêtre de réglages : menu des pages à gauche, pages en cartes, barre du bas
    (Enregistrer, tests, Stop). Les réglages ne sont écrits dans config.json qu'à « Enregistrer » ;
    les tests utilisent ceux de la fenêtre, même non enregistrés."""
    def __init__(self):
        super().__init__()
        self.title("Runner")
        appliquer_theme(self)
        icone_nette(self)
        larg, haut = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = max(1240, int(larg * 0.76)), max(840, int(haut * 0.82))
        w, h = min(w, larg - 40), min(h, haut - 80)
        self.geometry(f"{w}x{h}+{(larg - w) // 2}+{max(0, (haut - h) // 2 - 20)}")
        self.minsize(1100, 760)
        self.cfg = cl.charger_config()
        self.status = tk.StringVar(value="")
        if cl.ALERTES_CONFIG:
            self.after(300, lambda: messagebox.showwarning("Réglages", "\n".join(cl.ALERTES_CONFIG)))
        self.tests = set()                       # tests en cours (le bouton Stop n'apparaît qu'alors)
        self.processus_test = None
        self.apercu = None
        self.lecteur_voix = None

        # Menu à gauche
        tk.Frame(self, bg=BORD_CARTE, height=1).pack(side="top", fill="x")   # sous la barre de titre
        nav = ttk.Frame(self, style="Nav.TFrame", padding=(16, 22))
        nav.pack(side="left", fill="y")
        ttk.Frame(nav, style="Nav.TFrame", height=22).pack()
        tk.Frame(self, bg=BORD_CARTE, width=1).pack(side="left", fill="y")   # séparation menu / pages
        droite = ttk.Frame(self, style="Fond.TFrame")
        droite.pack(side="left", fill="both", expand=True)

        # Les pages (chaque section a sa propre carte arrondie)
        interieur = ttk.Frame(droite, style="Page.TFrame")
        interieur.pack(fill="both", expand=True, padx=(8, 8), pady=(8, 0))
        interieur.grid_rowconfigure(0, weight=1)
        interieur.grid_columnconfigure(0, weight=1)

        self.pages, self.boutons = {}, {}
        for titre, construire in [("Apps", self.page_apps), ("LED", self.page_leds),
                                  ("Voix", self.page_voix), ("Infos", self.page_infos),
                                  ("Musique", self.page_musique),
                                  ("Détection", self.page_detection), ("Système", self.page_systeme),
                                  ("Journal", self.page_journal), ("Aide", self.page_aide)]:
            if titre in ("Journal", "Aide"):          # ces pages occupent toute la hauteur
                page = ttk.Frame(interieur, style="Page.TFrame", padding=(26, 22))
                construire(page)
            else:
                page = PageDefilante(interieur)
                construire(page.contenu)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[titre] = page
            self.boutons[titre] = ttk.Button(nav, text=titre, style="Nav.TButton", width=14,
                                             command=lambda t=titre: self.afficher(t))
            self.boutons[titre].pack(fill="x", pady=2)
        # Version, en bas du menu
        tk.Label(nav, text=f"Runner {cl.VERSION}", bg=SURFACE, fg=ETEINT, font=(POLICE[0], 10)).pack(
            side="bottom", pady=(0, 4))
        self.afficher("Apps")
        self.bind_all("<MouseWheel>", self.molette)
        self.bind_all("<Button-1>", self.clic_ailleurs, add="+")
        for touche in ("<Control-s>", "<Control-S>"):        # Ctrl + S : enregistrer
            self.bind_all(touche, lambda e: (self.enregistrer(), "break")[1])
        self.sauve = self.empreinte(self.lire())            # pour repérer les changements non enregistrés
        en_fond(cl.oublier_jetons_google)               # restes de l'ancienne connexion Google

        # Barre du bas
        bas = ttk.Frame(droite, padding=16, style="Fond.TFrame")
        bas.pack(fill="x")
        ttk.Label(bas, textvariable=self.status, style="Fond.TLabel").pack(side="left")
        ttk.Button(bas, text="Tester tout", style="BarreAccent.TButton", command=self.tester_tout).pack(side="right")
        ttk.Button(bas, text="Enregistrer", style="Barre.TButton", command=self.enregistrer).pack(side="right", padx=(0, 8))
        self.bouton_stop = ttk.Button(bas, text="■  Stop", style="Barre.TButton", command=self.arreter)

        self.protocol("WM_DELETE_WINDOW", self.fermer)
        barre_titre_sombre(self)
        en_fond(lambda: cl.reparer_raccourcis(bureau=True))   # crée ou répare les raccourcis
        cl.CFG = self.lire()
        en_fond(cl.preparer_voix_en_boucle)
        self.prechargement_auto()

    def afficher(self, titre):
        self.page_actuelle = titre
        self.pages[titre].tkraise()
        if titre == "Journal":
            self.charger_journal(force=True)
        for t, b in self.boutons.items():
            b.configure(style="NavSel.TButton" if t == titre else "Nav.TButton")

    @staticmethod
    def clic_ailleurs(e):
        """Un clic hors d'un champ de saisie retire le focus du champ actif (et sa sélection).
        Un clic hors de la bulle ouverte (position, onglets, couleur…) la ferme en validant."""
        if Bulle.ouverte and not Bulle.ouverte.contient(e.widget):
            Bulle.ouverte.fermer(True)
        try:
            if not isinstance(e.widget, (tk.Entry, ttk.Entry, tk.Text, tk.Spinbox)):
                actif = e.widget.focus_get()
                if isinstance(actif, (tk.Entry, ttk.Entry)):
                    actif.selection_clear()
                e.widget.winfo_toplevel().focus_set()
        except (AttributeError, tk.TclError):
            pass                                  # éléments internes de Tk (liste déroulante…)

    def molette(self, e):
        page = self.pages.get(getattr(self, "page_actuelle", ""))
        try:
            dans_la_fenetre = e.widget.winfo_toplevel() is self     # pas dans une bulle ou le calibrage
        except (AttributeError, tk.TclError):
            dans_la_fenetre = False
        if isinstance(page, PageDefilante) and dans_la_fenetre:
            page.defiler(e)

    def carte(self, page, titre=None):
        """Nouvelle section (carte arrondie) en bas de la page ; renvoie le cadre où placer ses réglages."""
        aide = (lambda: self.ouvrir_aide(AIDE_SECTIONS[titre])) if titre in AIDE_SECTIONS else None
        c = Carte(page, titre, aide=aide)
        c.pack(fill="x", pady=(0, 18))
        return c.grille

    @staticmethod
    def ligne(f, rang, texte, widget):
        etiquette = ttk.Label(f, text=texte)
        etiquette.grid(row=rang, column=0, sticky="w", pady=14, padx=(0, 56))
        widget.grid(row=rang, column=1, sticky="w", pady=14)
        return etiquette

    def dire(self, message):
        """Met à jour la ligne d'état (appelable depuis un fil secondaire) et note dans le journal."""
        self.after(0, self.status.set, message)
        if message:
            cl.print(message)

    # ------------------------------- Pages -------------------------------
    def page_apps(self, page):
        f = self.carte(page, "Apps à lancer")
        self.cadre_apps = ttk.Frame(f)
        self.cadre_apps.pack(anchor="w", pady=4)
        for col, txt in enumerate(["App", "Arguments / onglets", "Écran", "Position"]):
            ttk.Label(self.cadre_apps, text=txt, style="Titre.TLabel").grid(
                row=0, column=col, padx=(0, 34), pady=(0, 2), sticky="w")
        self.lignes, self.prochain_rang = [], 1
        for app in self.cfg["apps"]:
            self.ajouter_app(app)
        boutons = ttk.Frame(f)
        boutons.pack(anchor="w", pady=(12, 0))
        ttk.Button(boutons, text="+ Ajouter une app", command=lambda: self.ajouter_app(
            {"exe": "", "ecran": "principal", "zone": "plein"})).pack(side="left")
        ttk.Button(boutons, text="▶  Tester les apps", command=self.tester_apps).pack(side="left", padx=14)

    def ajouter_app(self, app):
        ligne = LigneApp(self.cadre_apps, self.prochain_rang, app, self.supprimer_app, self.zones_prises)
        self.prochain_rang += 1
        self.lignes.append(ligne)

    def zones_prises(self, ligne):
        return [l.zone.get() for l in self.lignes if l is not ligne and l.ecran.get() == ligne.ecran.get()]

    def supprimer_app(self, ligne):
        ligne.detruire()
        self.lignes.remove(ligne)

    def page_leds(self, page):
        f = self.carte(page, "LED")
        c = self.cfg["leds"]
        self.led_active = tk.BooleanVar(value=c["active"])
        self.led_motif = tk.StringVar(value=c["motif"])
        self.led_couleur = tk.StringVar(value=c["couleur"])
        self.led_lum = tk.IntVar(value=c["luminosite"])
        self.led_duree = tk.DoubleVar(value=c["duree"])
        self.led_ip = tk.StringVar(value=c["ip"])
        self.ip_affichee = c["ip"]               # pour savoir si l'utilisateur l'a modifiée

        Case(f, "Allumer les LED", self.led_active).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        menu_motif = MenuDeroulant(f, textvariable=self.led_motif, values=cl.MOTIFS, width=18)
        et_motif = self.ligne(f, 1, "Motif de démarrage", menu_motif)
        cadre_c = ttk.Frame(f)
        pastille = tk.Canvas(cadre_c, width=46, height=30, bg=SURFACE, highlightthickness=0, cursor="hand2")

        def dessiner_pastille(*_):
            pastille.delete("all")
            arrondi(pastille, 1, 1, 45, 29, 7, fill=self.led_couleur.get(), outline=BORDURE)

        def choisir_couleur():
            if bouton.instate(["!disabled"]):
                SelecteurCouleur(bouton, self.led_couleur.get(), self.led_couleur.set)

        self.led_couleur.trace_add("write", dessiner_pastille)
        dessiner_pastille()
        pastille.pack(side="left")
        pastille.bind("<Button-1>", lambda e: choisir_couleur())
        bouton = ttk.Button(cadre_c, text="Choisir…", command=choisir_couleur)
        bouton.pack(side="left", padx=12)
        et_couleur = self.ligne(f, 2, "Couleur finale", cadre_c)
        curseur_lum = Curseur(f, self.led_lum, 1, 100, unite="%")
        et_lum = self.ligne(f, 3, "Luminosité", curseur_lum)
        curseur_duree = Curseur(f, self.led_duree, 0, 10, 0.5, unite="s")
        et_duree = self.ligne(f, 4, "Durée du motif", curseur_duree)
        cadre_ip = ttk.Frame(f)
        champ_ip = ttk.Entry(cadre_ip, textvariable=self.led_ip, width=18)
        champ_ip.pack(side="left")
        bouton_ip = ttk.Button(cadre_ip, text="Rechercher", command=self.chercher_leds)
        bouton_ip.pack(side="left", padx=12)
        et_ip = self.ligne(f, 5, "Adresse IP", cadre_ip)

        r = c.get("rythme", {})
        self.rythme_actif = tk.BooleanVar(value=r.get("actif", False))
        self.rythme_mode = tk.StringVar(value=cl.MODES_RYTHME.get(r.get("mode", "mono")))
        self.rythme_sens = tk.IntVar(value=int(r.get("sensibilite", 60)))
        ttk.Button(f, text="▶  Tester les LED", command=self.tester_leds).grid(
            row=6, column=0, columnspan=3, sticky="w", pady=(12, 0))
        f = self.carte(page, "Mode rythme")
        case_rythme = Case(f, "Suivre le rythme de la musique (remplace le motif de démarrage)",
                           self.rythme_actif)
        case_rythme.grid(row=7, column=0, columnspan=3, sticky="w", pady=(0, 8))
        menu_mode = MenuDeroulant(f, textvariable=self.rythme_mode, width=28,
                                  values=list(cl.MODES_RYTHME.values()))
        et_mode = self.ligne(f, 8, "Couleurs", menu_mode)
        curseur_sens = Curseur(f, self.rythme_sens, 0, 100, 5, unite="%")
        et_sens = self.ligne(f, 9, "Sensibilité", curseur_sens)
        self.rythme_avance = tk.IntVar(value=int(r.get("avance_ms", 150)))
        cadre_a = ttk.Frame(f)
        curseur_avance = Curseur(cadre_a, self.rythme_avance, 0, 500, 10, unite="ms")
        curseur_avance.pack(side="left")
        ttk.Label(cadre_a, style="Discret.TLabel", text="à augmenter si les LED sont en retard").pack(
            side="left", padx=12)
        et_avance = self.ligne(f, 10, "Avance des LED", cadre_a)
        self.rythme_eteindre = tk.BooleanVar(value=r.get("eteindre_silences", True))
        case_eteindre = Case(f, "Éteindre les LED pendant les silences (sinon luminosité minimum)",
                             self.rythme_eteindre)
        case_eteindre.grid(row=11, column=0, columnspan=3, sticky="w", pady=(10, 8))
        self.rythme_actif.trace_add("write", lambda *_: self.prechargement_auto())

        def griser(*_):
            """Grise les réglages sans effet : tout si les LED sont désactivées, le motif en mode
            rythme, les options du rythme sinon."""
            leds, rythme = self.led_active.get(), self.rythme_actif.get()
            groupes = [(leds and not rythme, [et_motif, menu_motif, et_duree, curseur_duree]),
                       (leds, [et_couleur, bouton, et_lum, curseur_lum, et_ip, champ_ip, bouton_ip,
                               case_rythme]),
                       (leds and rythme, [et_mode, menu_mode, et_sens, curseur_sens, et_avance,
                                          curseur_avance, case_eteindre])]
            for actif, widgets in groupes:
                for w in widgets:
                    if hasattr(w, "activer"):
                        w.activer(actif)
                    elif isinstance(w, ttk.Label):
                        w.configure(foreground="" if actif else ETEINT)
                    else:
                        w.state(["!disabled"] if actif else ["disabled"])
            pastille.configure(cursor="hand2" if leds else "")

        self.led_active.trace_add("write", griser)
        self.rythme_actif.trace_add("write", griser)
        griser()
        ttk.Button(f, text="▶  Tester le rythme (avec la musique)", command=self.tester_rythme).grid(
            row=12, column=0, columnspan=3, sticky="w", pady=(12, 0))

    def page_voix(self, page):
        f = self.carte(page, "Voix")
        v = self.cfg["voix"]
        self.voix_active = tk.BooleanVar(value=v["active"])
        self.voix = tk.StringVar(value=v["voix"])
        self.voix_ville = tk.StringVar(value=v["ville"])
        self.voix_secours = tk.StringVar(value=v["secours"])
        self.voix_delai = tk.DoubleVar(value=v["delai"])
        self.coords = (v["ville"], v["lat"], v["lon"])
        self.parties = {nom: (tk.BooleanVar(value=v["parties"][nom]["actif"]),
                              tk.StringVar(value=v["parties"][nom]["texte"])) for nom in cl.PARTIES}
        # Phrases des cas particuliers (cours : pas cours / plus cours ; mails : un seul / aucun)
        self.cas = {nom: {k: tk.StringVar(value=v["parties"][nom].get(k, "")) for k in cas}
                    for nom, cas in cl.CAS_PARTIES.items()}

        Case(f, "Runner parle au démarrage", self.voix_active).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        cadre_v = ttk.Frame(f)
        MenuDeroulant(cadre_v, textvariable=self.voix, values=cl.VOIX_DISPO, width=30).pack(side="left")
        BoutonIcone(cadre_v, "lecture", self.ecouter_voix).pack(side="left", padx=(12, 6))
        BoutonIcone(cadre_v, "stop", self.arreter_voix).pack(side="left")
        self.ligne(f, 1, "Voix", cadre_v)
        self.ligne(f, 2, "Phrase de secours", ttk.Entry(f, textvariable=self.voix_secours, width=58))
        self.ligne(f, 3, "Délai après la musique", Curseur(f, self.voix_delai, 0, 10, 0.5, unite="s"))

        f = self.carte(page, "Phrase principale")
        noms = {"accueil": "Accueil", "heure": "Heure", "meteo": "Météo", "cours": "Cours",
                "mails": "Mails", "fin": "Fin"}
        aides = {"heure": "{heure}", "meteo": "{temperature}  {ciel}  {ville}",
                 "cours": "{cours}  {heure_cours}  {salle}", "mails": "{nb_mails}  {expediteur}  {objet}"}
        for i, nom in enumerate(cl.PARTIES):
            actif, texte = self.parties[nom]
            Case(f, noms[nom], actif).grid(row=5 + i, column=0, sticky="w", pady=10, padx=(0, 56))
            ttk.Entry(f, textvariable=texte, width=58).grid(row=5 + i, column=1, sticky="w", pady=10)
            if nom in aides:
                cadre_aide = ttk.Frame(f)
                cadre_aide.grid(row=5 + i, column=2, sticky="w", padx=18)
                ttk.Label(cadre_aide, text=aides[nom], style="Discret.TLabel").pack(side="left")
                if nom in self.cas:
                    bouton_cas = ttk.Button(cadre_aide, text="Autres cas…")
                    bouton_cas.configure(command=lambda b=bouton_cas, n=nom: self.phrases_cas(n, b))
                    bouton_cas.pack(side="left", padx=(14, 0))
            actif.trace_add("write", lambda *_: self.maj_apercu())
            texte.trace_add("write", lambda *_: self.maj_apercu())
        for cas in self.cas.values():
            for var in cas.values():
                var.trace_add("write", lambda *_: self.maj_apercu())
        self.apercu_texte = tk.StringVar()
        ttk.Label(f, textvariable=self.apercu_texte, style="Discret.TLabel", wraplength=760,
                  justify="left").grid(row=11, column=1, columnspan=2, sticky="w", pady=(4, 10))
        self.maj_apercu()


    def maj_apercu(self):
        """Aperçu de la phrase avec l'heure actuelle (et une météo d'exemple si besoin)."""
        cfg_avant = cl.CFG
        try:
            cl.CFG = dict(cl.CFG, voix=dict(cl.CFG["voix"], ville=self.voix_ville.get(),
                                           parties=self.lire_parties()))
            if hasattr(self, "agenda_actif"):        # page Infos construite : ses réglages actuels
                cl.CFG["infos"] = self.lire_infos()
            meteo = cl._meteo["val"] or (6, 3)
            self.apercu_texte.set("Aperçu : « " + cl.texte_phrase(meteo, apercu=True) + " »")
        except Exception:
            pass
        finally:
            cl.CFG = cfg_avant

    def lire_parties(self):
        parties = {nom: {"actif": a.get(), "texte": t.get()} for nom, (a, t) in self.parties.items()}
        for nom, cas in self.cas.items():
            parties[nom].update({k: v.get() for k, v in cas.items()})
        return parties

    def phrases_cas(self, nom, ancre):
        """Phrases d'une partie selon le cas (cours : prochain / pas cours / plus cours ;
        mails : plusieurs / un seul / aucun)."""
        bulle = Bulle(ancre, max(0, ancre.winfo_rootx() - 420), ancre.winfo_rooty() + ancre.winfo_height() + 6)
        c = bulle.corps
        titre = {"cours": "Phrase des cours selon la journée", "mails": "Phrase des mails selon le nombre de nouveaux mails"}
        principal = {"cours": "Prochain cours", "mails": "Plusieurs"}
        tk.Label(c, text=titre[nom], bg=CHAMP, fg=DISCRET,
                 font=(POLICE[0], 11)).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        champs = [(principal[nom], self.parties[nom][1])] + [
            (libelle, self.cas[nom][k]) for k, libelle in cl.CAS_PARTIES[nom].items()]
        premier = None
        for i, (nom, var) in enumerate(champs, start=1):
            tk.Label(c, text=nom, bg=CHAMP, fg=TEXTE, font=POLICE).grid(row=i, column=0, sticky="w",
                                                                         pady=5, padx=(0, 18))
            champ = ttk.Entry(c, textvariable=var, width=58)
            champ.grid(row=i, column=1, sticky="w", pady=5)
            champ.bind("<Return>", lambda e: bulle.fermer())
            premier = premier or champ
        aide = {"cours": "Variables (prochain cours) : {cours}  {heure_cours}  {salle}.  Phrase vide : rien n'est dit.",
                "mails": "Variables : {nb_mails}  {expediteur}  {objet}.  « Aucun nouveau mail » vide : rien n'est dit."}
        tk.Label(c, text=aide[nom],
                 bg=CHAMP, fg=DISCRET, font=(POLICE[0], 11)).grid(row=4, column=0, columnspan=2, sticky="w",
                                                                  pady=(10, 0))
        ttk.Button(c, text="OK", style="BulleAccent.TButton", command=bulle.fermer).grid(
            row=5, column=1, sticky="e", pady=(12, 0))
        bulle.montrer(premier)

    def page_infos(self, page):
        # Météo : la ville (sa variable est créée avec la page Voix, qui l'utilise pour l'aperçu)
        f = self.carte(page, "Météo")
        cadre_ville = ttk.Frame(f)
        ttk.Entry(cadre_ville, textvariable=self.voix_ville, width=24).pack(side="left")
        self.etat_ville = ttk.Label(cadre_ville, style="Discret.TLabel")
        self.etat_ville.pack(side="left", padx=12)
        self.ligne(f, 0, "Ville", cadre_ville)
        ttk.Label(f, text="Pour la partie « Météo » de la phrase (page Voix). Vide : pas de météo.",
                  style="Discret.TLabel").grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 6))
        # Coordonnées cherchées en arrière-plan, 0,8 s après la dernière lettre tapée
        self.voix_ville.trace_add("write", lambda *_: self.chercher_ville_plus_tard())

        f = self.carte(page, "Emploi du temps")
        i = self.cfg["infos"]
        self.agenda_actif = tk.BooleanVar(value=i["agenda"].get("actif", False))
        self.agenda_lien = tk.StringVar(value=i["agenda"].get("lien", ""))
        self.mails_actif = tk.BooleanVar(value=i["mails"].get("actif", False))
        self.ouvrir_webmail = tk.BooleanVar(value=i.get("ouvrir_webmail", True))
        self.recap = tk.BooleanVar(value=i.get("recap", True))

        def aide(rang, texte):
            ttk.Label(f, text=texte, style="Discret.TLabel", wraplength=900, justify="left").grid(
                row=rang, column=0, columnspan=3, sticky="w", pady=(0, 6))

        Case(f, "Annoncer le prochain cours (partie « Cours » de la phrase, page Voix)", self.agenda_actif).grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(0, 6))
        ttk.Label(f, text="Calendrier (.ics)").grid(row=2, column=0, sticky="w", pady=8, padx=(0, 56))
        ttk.Entry(f, textvariable=self.agenda_lien, width=62).grid(row=2, column=1, sticky="w", pady=8)

        def choisir_ics():
            chemin = filedialog.askopenfilename(title="Choisir le fichier de l'emploi du temps",
                                                filetypes=[("Calendrier", "*.ics"), ("Tous les fichiers", "*.*")])
            if chemin:
                self.agenda_lien.set(os.path.normpath(chemin))
        ttk.Button(f, text="Choisir un fichier…", command=choisir_ics).grid(row=2, column=2, sticky="w", padx=(10, 0))
        aide(3, "Le lien d'export d'ADE (https:// ou webcal://) est conseillé : l'emploi du temps reste à jour tout "
                "seul. Un fichier .ics téléchargé marche aussi, mais il faut le remplacer à chaque changement.")
        ttk.Button(f, text="▶  Tester l'emploi du temps", command=self.tester_agenda).grid(
            row=4, column=0, columnspan=3, sticky="w", pady=(10, 0))

        f = self.carte(page, "Mails")
        Case(f, "Annoncer les nouveaux mails (partie « Mails » de la phrase)", self.mails_actif).grid(
            row=6, column=0, columnspan=3, sticky="w", pady=(0, 8))
        self.cadre_comptes = ttk.Frame(f)
        self.cadre_comptes.grid(row=7, column=0, columnspan=3, sticky="w")
        for col, txt in enumerate(["Nom", "Adresse", "Serveur IMAP", "Mot de passe", "Webmail"]):
            ttk.Label(self.cadre_comptes, text=txt, style="Titre.TLabel").grid(
                row=0, column=col, padx=(0, 24), sticky="w")
        self.comptes, self.rang_compte = [], 1
        for c in i["mails"].get("comptes", []):
            self.ajouter_compte(c)
        boutons = ttk.Frame(f)
        boutons.grid(row=8, column=0, columnspan=3, sticky="w", pady=(10, 0))
        for texte, modele in [("+ Gmail", COMPTES_TYPES["Gmail"]), ("+ Autre boîte mail", {})]:
            ttk.Button(boutons, text=texte, command=lambda m=modele: self.ajouter_compte(dict(m))).pack(
                side="left", padx=(0, 10))
        ttk.Button(boutons, text="▶  Tester les mails", command=self.tester_mails).pack(side="left", padx=(14, 0))
        ttk.Label(f, text="Mot de passe : tape-le puis Entrée (ou « Connecter ») : Runner vérifie la connexion "
                          "et le garde dans Windows. Gmail : un mot de passe d'application (« Créer › » ; la "
                          "validation en deux étapes doit être activée), pas ton mot de passe Google.",
                  style="Discret.TLabel",
                  wraplength=900, justify="left").grid(row=9, column=0, columnspan=3, sticky="w", pady=(12, 0))

        f = self.carte(page, "Au lancement")
        Case(f, "Ouvrir les webmails dans le navigateur au lancement", self.ouvrir_webmail).grid(
            row=11, column=0, columnspan=3, sticky="w", pady=(0, 6))
        Case(f, "Afficher le récap à l'écran au lancement (cours du jour, nouveaux mails)", self.recap).grid(
            row=12, column=0, columnspan=3, sticky="w", pady=9)
        ttk.Button(f, text="▶  Voir le récap", command=self.voir_recap).grid(
            row=13, column=0, columnspan=3, sticky="w", pady=(10, 0))

    def adresse_en_double(self, ligne):
        """Un autre compte a-t-il la même adresse ? (Ils partageraient le même mot de passe.)"""
        a = ligne.adresse.get().strip().lower()
        return bool(a) and any(c is not ligne and c.adresse.get().strip().lower() == a for c in self.comptes)

    def verifier_doublons(self):
        """Signale au bout de chaque ligne une adresse déjà utilisée par un autre compte."""
        for c in getattr(self, "comptes", []):
            double = self.adresse_en_double(c)
            if double:
                c.montrer_etat("adresse déjà utilisée par un autre compte", False)
            elif c.etat.cget("text") == "adresse déjà utilisée par un autre compte":
                c.montrer_etat("")

    def ajouter_compte(self, compte):
        self.comptes.append(LigneCompte(self.cadre_comptes, self.rang_compte, compte, self.supprimer_compte, self))
        self.rang_compte += 1

    def supprimer_compte(self, ligne):
        """Retire le compte, et efface aussi son mot de passe de Windows."""
        adresse = ligne.valeur()["adresse"]
        if adresse and not messagebox.askyesno(
                "Supprimer le compte", f"Supprimer {adresse} ?\n\nSon mot de passe sera aussi effacé de Windows."):
            return
        if adresse:
            try:
                cl.oublier_mot_de_passe(adresse)
            except Exception as e:
                cl.print(f"Effacement du mot de passe de {adresse} impossible : {e}")
            self.status.set(f"{adresse} supprimé : pense à enregistrer")
        ligne.detruire()
        self.comptes.remove(ligne)
        self.verifier_doublons()

    def lire_infos(self):
        return {"agenda": {"actif": self.agenda_actif.get(), "lien": self.agenda_lien.get().strip()},
                "mails": {"actif": self.mails_actif.get(),
                          "comptes": [c.valeur() for c in self.comptes if c.valeur()["adresse"]]},
                "ouvrir_webmail": self.ouvrir_webmail.get(), "recap": self.recap.get()}

    def enregistrer_mots_de_passe(self, verifier=True):
        """Mots de passe tapés mais pas encore validés (sans Entrée). verifier : connexion essayée
        d'abord, et mot de passe gardé seulement s'il marche (Enregistrer) ; sinon, gardé tout de
        suite (Voir le récap)."""
        for c in self.comptes:
            if verifier:
                if c.mdp.get() and c.adresse.get().strip():
                    c.connecter()
                continue
            mdp, adresse = c.mdp.get(), c.adresse.get().strip()
            if est_gmail_imap(c.serveur.get()):
                mdp = mdp.replace(" ", "")               # Google l'affiche en 4 groupes de 4 lettres
            if mdp and adresse:
                try:
                    cl.enregistrer_mot_de_passe(adresse, mdp)
                    c.mdp.set("")
                    c.etat_mdp()
                except Exception as e:
                    messagebox.showwarning("Mot de passe", f"Impossible d'enregistrer le mot de passe de {adresse} : {e}")

    def tester_agenda(self):
        self.reglages_actuels()
        if not (cl.CFG["infos"]["agenda"]["actif"] and cl.CFG["infos"]["agenda"]["lien"]):
            self.status.set("Coche « Annoncer le prochain cours » et indique le lien ou le fichier du calendrier")
            return
        self.status.set("Lecture de l'emploi du temps…")

        def tester():
            try:
                os.remove(cl._cache("agenda.ics"))         # téléchargement forcé
            except OSError:
                pass
            tous = cl.agenda()
            if not tous:
                self.dire("Emploi du temps : aucun cours lu (lien ou fichier correct ? voir le journal)")
                return
            jour = cl.cours_du_jour(tous)
            if jour:
                d, _, titre, lieu = jour[0]
                self.dire(f"Emploi du temps ✓ {len(tous)} cours lus ; prochain aujourd'hui : {titre} à "
                          f"{d:%H:%M}{' (' + lieu + ')' if lieu else ''}")
            else:
                self.dire(f"Emploi du temps ✓ {len(tous)} cours lus ; plus de cours aujourd'hui")
        en_fond(tester)

    def tester_mails(self):
        self.reglages_actuels()
        comptes = [(c.valeur(), c.mdp.get()) for c in self.comptes if c.valeur()["adresse"]]
        if not comptes:
            self.status.set("Ajoute d'abord un compte mail")
            return
        self.status.set("Lecture des mails…")

        def tester():
            res = []
            for compte, mdp in comptes:
                try:
                    b = cl.lire_boite(compte, mdp or None)
                    res.append(f"{compte['nom'] or compte['adresse']} : {b['nouveaux']} nouveaux "
                               f"({b['non_lus']:,} non lus) ✓".replace(",", " "))
                except Exception as e:
                    res.append(f"{compte['nom'] or compte['adresse']} : {e}")
            self.dire(" · ".join(res))
        en_fond(tester)

    def voir_recap(self):
        self.enregistrer_mots_de_passe(verifier=False)
        self.reglages_actuels()
        cl._mails["t"] = 0                                  # relecture des mails
        self.status.set("Préparation du récap…")
        en_fond(lambda: (cl.ouvrir_recap(), self.dire("")))

    def page_musique(self, page):
        f = self.carte(page, "Musique")
        m = self.cfg["musique"]
        self.musique = tk.StringVar(value=m["fichier"] or AUCUNE)
        self.vol = tk.IntVar(value=m["volume_pct"])
        self.vol_voix = tk.IntVar(value=m["pendant_voix_pct"])
        self.jusqu_a_la_fin = tk.BooleanVar(value=m.get("jusqu_a_la_fin", True))
        self.duree_max = tk.IntVar(value=int(m.get("duree_max_s", 60)))
        self.fondu_fin = tk.DoubleVar(value=m.get("fondu_fin_s", 3.0))

        cadre_m = ttk.Frame(f)
        self.menu_musique = MenuDeroulant(cadre_m, textvariable=self.musique, width=30,
                                          postcommand=self.lister_musiques)
        self.lister_musiques()
        self.menu_musique.bind("<<ComboboxSelected>>", self.choisir_musique)
        self.menu_musique.pack(side="left")
        BoutonIcone(cadre_m, "lecture", self.ecouter_musique).pack(side="left", padx=(12, 6))
        BoutonIcone(cadre_m, "stop", self.arreter_musique).pack(side="left")
        self.puce_rythme = tk.Label(cadre_m, bg=SURFACE, font=(POLICE[0], 11))
        self.puce_rythme.pack(side="left", padx=(16, 0))
        self.musique.trace_add("write", lambda *_: self.prechargement_auto())
        self.ligne(f, 0, "Musique", cadre_m)
        self.ligne(f, 1, "Volume", Curseur(f, self.vol, 0, 100, 5, unite="%"))
        cadre_b = ttk.Frame(f)
        Curseur(cadre_b, self.vol_voix, 0, 100, 5, unite="%").pack(side="left")
        ttk.Label(cadre_b, style="Discret.TLabel", text="100 % = pas de baisse").pack(side="left", padx=12)
        self.ligne(f, 2, "Pendant la voix", cadre_b)
        try:
            sorties = cl.sorties_dispo()
        except Exception:
            sorties = []
        self.sortie = tk.StringVar(value=self.cfg.get("sortie_audio") or SORTIE_AUTO)
        self.ligne(f, 3, "Sortie audio", MenuDeroulant(f, textvariable=self.sortie, width=46,
                                                       values=[SORTIE_AUTO] + sorties))
        f = self.carte(page, "Durée")
        Case(f, "Jouer la musique jusqu'à la fin", self.jusqu_a_la_fin).grid(
            row=5, column=0, columnspan=3, sticky="w", pady=(0, 8))
        curseur_max = Curseur(f, self.duree_max, 10, 600, 10, unite="s")
        et_max = self.ligne(f, 6, "Sinon, arrêter après", curseur_max)
        self.ligne(f, 7, "Fondu de fin", Curseur(f, self.fondu_fin, 0, 10, 0.5, unite="s"))

        def griser_duree(*_):                    # sans effet si la musique est jouée jusqu'au bout
            actif = not self.jusqu_a_la_fin.get()
            curseur_max.activer(actif)
            et_max.configure(foreground="" if actif else ETEINT)

        self.jusqu_a_la_fin.trace_add("write", griser_duree)
        griser_duree()
        ttk.Label(f, style="Discret.TLabel",
                  text="Pour couper la musique : touche Lecture/Pause ou Stop du clavier, ou Ctrl + Alt + M").grid(
            row=8, column=0, columnspan=3, sticky="w", pady=(10, 0))

    def page_detection(self, page):
        f = self.carte(page, "Micro")
        d = self.cfg["detection"]
        try:
            micros = cl.micros_dispo()
        except Exception:
            micros = []
        self.micro = tk.StringVar(value=self.cfg["micro"] or "(par défaut)")
        self.ligne(f, 0, "Micro", MenuDeroulant(f, textvariable=self.micro, width=40,
                                                values=["(par défaut)"] + micros))
        self.det = {}
        f = self.carte(page, "Détection des claps")
        reglages = [("brillance_min", "Brillance min", 0.02, 0.5, 0.01),
                    ("attaque_min", "Attaque min", 2, 20, 0.5),
                    ("decroissance_max", "Décroissance max", 0.05, 0.6, 0.01),
                    ("fond_min", "Au-dessus du bruit de fond", 2, 20, 0.5),
                    ("seuil_min", "Volume minimum", 0.005, 0.1, 0.005),
                    ("ecart_max", "Écart max entre 2 claps", 0.4, 1.5, 0.05)]
        for i, (cle, txt, mini, maxi, pas) in enumerate(reglages, start=1):
            self.det[cle] = tk.DoubleVar(value=d[cle])
            self.ligne(f, i, txt, Curseur(f, self.det[cle], mini, maxi, pas,
                                          unite={"ecart_max": "s", "fond_min": "fois"}.get(cle, "")))
        boutons = ttk.Frame(f)
        boutons.grid(row=8, column=0, columnspan=3, sticky="w", pady=(12, 0))
        ttk.Button(boutons, text="▶  Calibrer automatiquement", style="Accent.TButton",
                   command=lambda: ouvrir_une_fois(self, "fenetre_calibrage", Calibrage)).pack(side="left")
        ttk.Button(boutons, text="Valeurs par défaut", command=self.detection_par_defaut).pack(side="left", padx=14)
        ttk.Button(boutons, text="▶  Mode réglage (tester sans lancer Runner)",
                   command=lambda: ouvrir_une_fois(self, "fenetre_reglage", ModeReglage)).pack(side="left")

    def detection_par_defaut(self):
        for cle, var in self.det.items():
            var.set(cl.DEFAUT["detection"][cle])
        self.status.set("Détection : valeurs par défaut (pense à enregistrer)")

    def page_systeme(self, page):
        f = self.carte(page, "Démarrage")
        sy = self.cfg["systeme"]
        self.demarrage = tk.BooleanVar(value=os.path.exists(cl.RACCOURCI_DEMARRAGE))
        self.reveil_initial = sy.get("reveil", False)
        self.reveil = tk.BooleanVar(value=self.reveil_initial)

        def verifier_reveil():                   # schtasks prend un instant : sans bloquer l'ouverture
            try:
                cl.reparer_reveil()                  # tâche refaite si elle lance un ancien fichier
                actif = cl.reveil_actif()
            except Exception:
                return
            def appliquer():
                self.reveil_initial = actif
                self.reveil.set(actif)
            self.after(0, appliquer)
        en_fond(verifier_reveil)
        self.point_acces = tk.BooleanVar(value=sy["point_acces"])
        self.attente_max = tk.DoubleVar(value=sy.get("attente_max", 3.0))
        self.ecoute_max = tk.IntVar(value=int(sy.get("ecoute_max_min", 10)))
        self.raccourci = tk.StringVar(value=cl.RACCOURCIS.get(sy.get("raccourci", ""), sy.get("raccourci", "")))
        Case(f, "Lancer Runner à l'ouverture de session Windows", self.demarrage).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 9))
        Case(f, "Lancer Runner à la sortie de veille", self.reveil).grid(
            row=1, column=0, columnspan=3, sticky="w", pady=9)
        Case(f, "Activer le point d'accès Wi-Fi du PC au lancement de Runner", self.point_acces).grid(
            row=2, column=0, columnspan=3, sticky="w", pady=9)
        ttk.Button(f, text="▶  Activer le point d'accès maintenant", command=self.activer_wifi).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))
        f = self.carte(page, "Écoute et raccourci")
        self.ligne(f, 5, "Attente max avant lancement", Curseur(f, self.attente_max, 1, 15, 0.5, unite="s"))
        cadre_e = ttk.Frame(f)
        Curseur(cadre_e, self.ecoute_max, 0, 60, 1, unite="min").pack(side="left")
        ttk.Label(cadre_e, style="Discret.TLabel", text="0 = jamais").pack(side="left", padx=12)
        self.ligne(f, 6, "Arrêt de l'écoute sans clap", cadre_e)
        cadre_r = ttk.Frame(f)
        MenuDeroulant(cadre_r, textvariable=self.raccourci, values=list(cl.RACCOURCIS.values()),
                      width=20).pack(side="left")
        aide_r = ttk.Label(cadre_r, style="Discret.TLabel")
        aide_r.pack(side="left", padx=12)

        def maj_aide_raccourci(*_):              # le raccourci n'existe que si Runner tourne
            if self.demarrage.get():
                aide_r.configure(text="déclenche Runner comme un double clap, toute la session", foreground=DISCRET)
            else:
                aide_r.configure(text="ne marche que si Runner tourne : coche « Lancer Runner à l'ouverture "
                                      "de session »", foreground="#e0b35a")
        self.demarrage.trace_add("write", maj_aide_raccourci)
        maj_aide_raccourci()
        self.ligne(f, 7, "Raccourci clavier", cadre_r)

        f = self.carte(page, "Désinstallation")
        ttk.Label(f, style="Discret.TLabel", wraplength=900, justify="left",
                  text="Retire Runner de ce PC sans laisser de trace : réglages, mots de passe, lancement "
                       "automatique, raccourcis, fichiers temporaires et dossier. Tes "
                       "musiques ne sont supprimées que si tu le demandes.").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        ttk.Button(f, text="Désinstaller Runner…", command=self.desinstaller).grid(row=1, column=0, sticky="w")

    def desinstaller(self):
        bat = os.path.join(cl.DOSSIER, "desinstaller.bat")
        if not os.path.exists(bat):
            messagebox.showerror("Désinstallation", "desinstaller.bat est introuvable dans le dossier de Runner.")
            return
        if messagebox.askyesno("Désinstallation", "La fenêtre de réglages va se fermer et la désinstallation "
                                                  "s'ouvrir. Elle te demandera confirmation avant de supprimer "
                                                  "quoi que ce soit. Continuer ?"):
            os.startfile(bat)
            self.after(300, self.fermer)              # libère les fichiers du dossier

    def page_aide(self, page):
        carte = Carte(page, "Aide", remplir=True)
        carte.pack(fill="both", expand=True)
        self.aide = VueAide(carte.grille)
        self.aide.pack(fill="both", expand=True)

    def ouvrir_aide(self, titre):
        """Lien « Aide » d'une section : page Aide, au bon passage de la documentation."""
        self.afficher("Aide")
        self.update_idletasks()
        self.aide.aller_a(titre)

    def page_journal(self, page):
        carte = Carte(page, "Journal", remplir=True, aide=lambda: self.ouvrir_aide("Journal"))
        carte.pack(fill="both", expand=True)
        f = carte.grille
        barre = ttk.Frame(f)
        barre.pack(fill="x", pady=(0, 12))
        self.alertes_seulement = tk.BooleanVar(value=False)
        Case(barre, "Alertes et erreurs seulement", self.alertes_seulement).pack(side="left")
        ttk.Button(barre, text="Ouvrir le fichier", command=self.ouvrir_journal).pack(side="right")
        ttk.Button(barre, text="Effacer", command=self.effacer_journal).pack(side="right", padx=8)
        cadre = tk.Frame(f, bg=FONCE)
        cadre.pack(fill="both", expand=True)
        self.texte_journal = tk.Text(cadre, bg=CHAMP, fg=TEXTE, font=("Consolas", 11), relief="flat",
                                     bd=0, wrap="none", padx=14, pady=10, highlightthickness=0,
                                     insertbackground=TEXTE, state="disabled")
        defile = ttk.Scrollbar(cadre, orient="vertical", command=self.texte_journal.yview)
        self.texte_journal.configure(yscrollcommand=defile.set)
        defile.pack(side="right", fill="y", padx=(0, 1), pady=1)
        self.texte_journal.pack(side="left", fill="both", expand=True, padx=(1, 0), pady=1)
        self.texte_journal.tag_configure("date", foreground=DISCRET)
        self.texte_journal.tag_configure("WARNING", foreground="#e0b35a")
        self.texte_journal.tag_configure("ERROR", foreground="#e8735f")
        self.alertes_seulement.trace_add("write", lambda *_: self.charger_journal(force=True))
        self.page_actuelle, self._journal_modif = "Apps", None
        self.after(1500, self.surveiller_journal)

    def surveiller_journal(self):
        """Toutes les 1,5 s : journal rafraîchi (si affiché), pastille du préchargement, et bouton
        Stop proposé quand Runner lance la musique en arrière-plan."""
        if self.page_actuelle == "Journal":
            self.charger_journal()
        self.maj_puce()
        # Lancement par clap en arrière-plan (démarrage, sortie de veille) : on propose « Stop »
        en_cours = cl.lancement_en_cours() and not (self.processus_test and self.processus_test.poll() is None)
        if en_cours and "fond" not in self.tests:
            self.tests.add("fond")
            self.status.set("Musique lancée par Runner en cours")
            self.bouton_stop.pack(side="right", padx=(0, 8))
        elif not en_cours and "fond" in self.tests:
            self.fin_test("fond", "")
        self.after(1500, self.surveiller_journal)

    def charger_journal(self, force=False):
        """Affiche les 800 dernières lignes de runner.log (relu seulement s'il a changé)."""
        try:
            modif = os.path.getmtime(cl.FICHIER_LOG)
            with open(cl.FICHIER_LOG, encoding="utf-8", errors="replace") as fichier:
                fichier.seek(max(0, os.path.getsize(cl.FICHIER_LOG) - 300_000))
                lignes = fichier.read().splitlines()[-800:]
        except OSError:
            modif, lignes = None, ["(journal vide)"]
        if modif == self._journal_modif and not force:
            return
        self._journal_modif = modif
        t = self.texte_journal
        en_bas = t.yview()[1] > 0.98
        t.configure(state="normal")
        t.delete("1.0", "end")
        niveau = "INFO"
        for ligne in lignes:
            m = re.match(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\s+(\w+)\s+(.*)$", ligne)
            if m:
                niveau = m.group(2)
            if self.alertes_seulement.get() and niveau == "INFO":
                continue
            if m:
                t.insert("end", m.group(1) + "  ", "date")
                t.insert("end", m.group(3) + "\n", niveau if niveau != "INFO" else ())
            else:                                       # suite d'une erreur (détail technique)
                t.insert("end", ligne + "\n", niveau if niveau != "INFO" else ())
        t.configure(state="disabled")
        if en_bas or force:
            t.see("end")

    def effacer_journal(self):
        try:
            open(cl.FICHIER_LOG, "w").close()
            self.status.set("Journal effacé")
        except OSError as e:
            self.status.set(f"Impossible d'effacer le journal : {e}")
        self.charger_journal(force=True)

    def ouvrir_journal(self):
        if os.path.exists(cl.FICHIER_LOG):
            os.startfile(cl.FICHIER_LOG)

    # --------------------------- Lecture / écriture ---------------------------
    def lire(self):
        # Ville pas encore trouvée (recherche en cours) : coordonnées « inconnues » (0, 0), que
        # Runner cherchera lui-même au moment de dire la météo
        ville_coords, lat, lon = self.coords
        if ville_coords != self.voix_ville.get().strip():
            lat, lon = 0.0, 0.0
        musique = self.musique.get()
        return {
            "micro": "" if self.micro.get() == "(par défaut)" else self.micro.get(),
            "detection": {k: round(v.get(), 3) for k, v in self.det.items()},
            "leds": {"active": self.led_active.get(), "ip": self.ip_a_enregistrer(),
                     "motif": self.led_motif.get(), "couleur": self.led_couleur.get(),
                     "luminosite": self.led_lum.get(), "duree": nombre(self.led_duree, 3.0),
                     "rythme": {"actif": self.rythme_actif.get(),
                                "mode": next((k for k, v in cl.MODES_RYTHME.items()
                                              if v == self.rythme_mode.get()), "mono"),
                                "sensibilite": self.rythme_sens.get(),
                                "avance_ms": self.rythme_avance.get(),
                                "eteindre_silences": self.rythme_eteindre.get()}},
            "voix": {"active": self.voix_active.get(), "voix": self.voix.get().strip(),
                     "ville": self.voix_ville.get().strip(), "lat": lat, "lon": lon,
                     "delai": nombre(self.voix_delai, 1.0), "parties": self.lire_parties(),
                     "secours": self.voix_secours.get().strip()},
            "musique": {"fichier": "" if musique == AUCUNE else musique,
                        "volume_pct": self.vol.get(), "pendant_voix_pct": self.vol_voix.get(),
                        "jusqu_a_la_fin": self.jusqu_a_la_fin.get(),
                        "duree_max_s": int(nombre(self.duree_max, 60)),
                        "fondu_fin_s": nombre(self.fondu_fin, 3.0)},
            "apps": [v for v in (l.valeur() for l in self.lignes) if v["exe"]],
            "sortie_audio": "" if self.sortie.get() == SORTIE_AUTO else self.sortie.get(),
            "systeme": {"point_acces": self.point_acces.get(),
                        "demarrage_session": self.demarrage.get(),
                        "reveil": self.reveil.get(),
                        "attente_max": nombre(self.attente_max, 3.0),
                        "ecoute_max_min": int(nombre(self.ecoute_max, 10)),
                        "raccourci": next((k for k, v in cl.RACCOURCIS.items() if v == self.raccourci.get()),
                                          self.raccourci.get())},
            "infos": self.lire_infos(),
        }

    def ip_a_enregistrer(self):
        """Adresse tapée ou trouvée dans la fenêtre ; sinon celle que Runner a pu mémoriser
        entre-temps dans config.json (elle n'est donc jamais écrasée par une ancienne)."""
        ip = self.led_ip.get().strip()
        if ip and ip != self.ip_affichee:
            return ip
        try:
            with open(cl.FICHIER_CONFIG_REEL, encoding="utf-8") as f:
                ip_fichier = json.load(f).get("leds", {}).get("ip", "")
        except (OSError, ValueError, AttributeError):
            ip_fichier = ""
        return ip_fichier or ip

    def chercher_ville_plus_tard(self):
        if getattr(self, "_ville_minuteur", None):
            self.after_cancel(self._ville_minuteur)
        self._ville_minuteur = self.after(800, self.chercher_ville)

    def chercher_ville(self):
        """Coordonnées de la ville (pour la météo), cherchées sans bloquer la fenêtre."""
        ville = self.voix_ville.get().strip()
        if not ville:                                # pas de ville : pas de météo
            self.coords = ("", 0.0, 0.0)
            self.etat_ville.configure(text="")
            return
        if ville == self.coords[0]:
            self.etat_ville.configure(text="")
            return
        self.etat_ville.configure(text="recherche…", foreground=DISCRET)

        def resultat(pos):
            if ville != self.voix_ville.get().strip():   # le nom a encore changé entre-temps
                return
            if pos:                                  # le lieu retenu, utile pour les homonymes
                self.coords = (ville, pos[0], pos[1])
                self.etat_ville.configure(text=f"✓  {pos[2]}", foreground=DISCRET)
            elif pos is False:
                self.etat_ville.configure(text="ville introuvable : la météo ne sera pas dite", foreground="#e0b35a")
            else:                                    # Runner réessaiera de lui-même au lancement
                self.etat_ville.configure(text="pas de connexion : la ville sera cherchée au lancement",
                                          foreground="#e0b35a")
        en_fond(lambda: (lambda pos: self.after(0, resultat, pos))(cl.geocoder(ville)))

    def reglages_actuels(self):
        """Réglages de la fenêtre (enregistrés ou non), appliqués aux tests."""
        cl.CFG = self.lire()
        return cl.CFG

    def enregistrer(self):
        """Écrit config.json, puis applique ce qui touche Windows : lancement au démarrage,
        à la sortie de veille, mots de passe IMAP."""
        doubles = sorted({c.adresse.get().strip() for c in getattr(self, "comptes", []) if self.adresse_en_double(c)})
        if doubles:
            self.afficher("Infos")
            messagebox.showwarning("Comptes mail", "Deux comptes ont la même adresse : " + ", ".join(doubles) +
                                   ".\n\nIls partageraient le même mot de passe. Supprime l'un des deux (✕), "
                                   "puis enregistre à nouveau.")
            return None
        cfg = self.reglages_actuels()
        try:
            cl.sauver_config(cfg)
        except OSError as e:
            messagebox.showerror("Enregistrement", f"Impossible d'enregistrer les réglages : {e}")
            return cfg
        self.enregistrer_mots_de_passe()
        reveil_change = cfg["systeme"]["reveil"] != self.reveil_initial
        self.reveil_initial = cfg["systeme"]["reveil"]

        def windows():
            """Raccourci de démarrage, tâche de sortie de veille et Runner en arrière-plan : en
            arrière-plan (PowerShell et schtasks prennent une à deux secondes)."""
            alerte = lambda titre, texte: self.after(0, lambda: messagebox.showwarning(titre, texte))
            try:
                cl.regler_demarrage_session(cfg["systeme"]["demarrage_session"])
            except Exception as e:
                alerte("Démarrage", f"Impossible de régler le lancement au démarrage : {e}")
            if reveil_change:
                try:
                    cl.regler_reveil(cfg["systeme"]["reveil"])
                except Exception as e:
                    alerte("Sortie de veille", f"Impossible de régler le lancement à la sortie de veille : {e}")
            if cfg["systeme"]["demarrage_session"] and not cl.runner_en_arriere_plan():
                # Sans attendre la prochaine session : Runner démarre maintenant (écoute + raccourci)
                subprocess.Popen([cl.lanceur_python(), os.path.join(cl.DOSSIER, "runner.py")],
                                 cwd=cl.DOSSIER, creationflags=cl.DETACHE)
                cl.print("Runner démarré en arrière-plan (écoute des claps et raccourci clavier)")
        en_fond(windows)
        self.ip_affichee = cfg["leds"]["ip"]
        self.led_ip.set(cfg["leds"]["ip"])
        self.sauve = self.empreinte(self.lire())        # état enregistré, tel que la fenêtre le relit
        self.status.set("Réglages enregistrés ✓")
        return cfg

    # -------------------------------- Tests --------------------------------
    def debut_test(self, nom, message):
        """Un test commence : message en bas et bouton Stop."""
        cl.print(f"Test « {nom} » : {message}")
        self.tests.add(nom)
        cl.ARRET.clear()
        cl.ARRET_LEDS.clear()
        self.status.set(message)
        self.bouton_stop.pack(side="right", padx=(0, 8))

    def fin_test(self, nom, message=None):
        """Un test est fini (appelable depuis un fil secondaire) : Stop caché quand plus rien ne tourne."""
        if message:
            cl.print(f"Test « {nom} » : {message}")

        def fin():
            self.tests.discard(nom)
            if message is not None:
                self.status.set(message)
            if not self.tests:
                self.bouton_stop.pack_forget()
        self.after(0, fin)

    def tester_tout(self):
        """Comme à l'allumage du PC : point d'accès, écoute du clap, puis tout le lancement.
        Utilise les réglages de la fenêtre, même non enregistrés."""
        if self.processus_test and self.processus_test.poll() is None:
            self.status.set("Un test est déjà en cours")
            return
        fichier = os.path.join(tempfile.gettempdir(), "runner_test_config.json")
        with open(fichier, "w", encoding="utf-8") as f:
            json.dump(self.reglages_actuels(), f, ensure_ascii=False)
        self.processus_test = subprocess.Popen(
            [PYTHON, os.path.join(cl.DOSSIER, "runner.py"), "--config", fichier],
            cwd=cl.DOSSIER, creationflags=subprocess.CREATE_NO_WINDOW)   # suivi dans le journal
        self.debut_test("clap", "En écoute : tape deux fois dans tes mains…")
        self.surveiller_test()

    def surveiller_test(self):
        p = self.processus_test
        if p and p.poll() is None:
            self.after(500, self.surveiller_test)
        elif "clap" in self.tests:
            self.fin_test("clap", "Test terminé")

    def tester_apps(self):
        self.reglages_actuels()
        self.debut_test("apps", "Lancement des apps…")
        en_fond(lambda: (cl.lancer_et_placer_apps(), self.fin_test("apps", "Apps lancées et placées ✓")))

    def tester_leds(self):
        self.reglages_actuels()
        self.debut_test("leds", "Test des LED…")
        motif = "fixe" if self.rythme_actif.get() else None
        en_fond(lambda: (cl.animer_leds(motif=motif), self.fin_test("leds", "Test des LED terminé")))

    def musique_choisie(self):
        m = self.musique.get() if hasattr(self, "musique") else AUCUNE
        return cl.chemin_musique(m, silencieux=True) if m not in (AUCUNE, PARCOURIR) else None

    def maj_puce(self):
        """Pastille à côté de la musique : fichier introuvable, ou rythme préchargé, en cours ou à faire."""
        if not hasattr(self, "puce_rythme"):
            return
        f = self.musique_choisie()
        if not f and self.musique.get() not in (AUCUNE, PARCOURIR, ""):
            self.puce_rythme.configure(text="⚠  Fichier introuvable (supprimé ou déplacé ?)", fg="#e0b35a")
            return
        if not (self.rythme_actif.get() and f):
            self.puce_rythme.configure(text="")
            return
        etat = "en_cours" if getattr(self, "_prechargement", None) == f else cl.etat_prechargement(f)
        texte, couleur = {"pret": ("●  Rythme préchargé", "#8fbf7a"),
                          "en_cours": ("◌  Préchargement…", ACCENT),
                          "absent": ("○  Pas encore préchargé", DISCRET)}[etat]
        self.puce_rythme.configure(text=texte, fg=couleur)

    def prechargement_auto(self):
        """Précharge le rythme de la musique choisie dès que c'est nécessaire (mode rythme actif)."""
        f = self.musique_choisie()
        if f and self.rythme_actif.get() and cl.etat_prechargement(f) == "absent" \
                and getattr(self, "_prechargement", None) != f:
            self._prechargement = f

            def precharger():
                cl.precharger_rythme(f)
                self._prechargement = None
                self.after(0, self.maj_puce)
            en_fond(precharger)
        self.maj_puce()

    def tester_rythme(self):
        """Précharge si besoin, joue la musique choisie et fait suivre son rythme aux LED."""
        self.arreter_apercu()
        self.reglages_actuels()
        f = self.musique_choisie()
        if not f:
            self.status.set("Choisis d'abord une musique (page Musique)")
            return
        self.debut_test("rythme", "Test du rythme…")
        volume = self.vol.get() / 100

        def suivre():
            if cl.etat_prechargement(f) != "pret":
                self.dire("Préchargement du rythme…")
                self._prechargement = f
                self.after(0, self.maj_puce)
                ok = cl.precharger_rythme(f)
                self._prechargement = None
                self.after(0, self.maj_puce)
                if not ok:
                    self.fin_test("rythme", "Préchargement impossible (voir le journal)")
                    return
            ips, _ = cl.trouver_leds()
            if not ips:
                self.fin_test("rythme", "Aucune LED trouvée")
                return
            if cl.ARRET.is_set():
                self.fin_test("rythme", "")
                return
            try:
                self.apercu = lecteur = cl.Lecteur(f, volume).jouer()
            except Exception as e:
                self.fin_test("rythme", f"Lecture impossible : {e}")
                return
            self.dire("Les LED suivent la musique…")
            cl.rythme_leds(lecteur, ips, f)
            self.fin_test("rythme", "Test du rythme terminé")
        en_fond(suivre)

    def chercher_leds(self):
        self.status.set("Recherche des LED…")

        def chercher():
            trouvees = cl.chercher_leds(2.0)
            if trouvees:
                ip, sku = next(iter(trouvees.items()))
                self.after(0, self.led_ip.set, ip)
                self.dire(f"LED trouvée : {sku} à {ip}")
            else:
                self.dire("Aucune LED trouvée")
        en_fond(chercher)

    def ecouter_voix(self):
        self.reglages_actuels()
        self.debut_test("voix", "Synthèse de la voix…")

        def ecouter():
            try:
                f = os.path.join(tempfile.gettempdir(), "runner_apercu.wav")
                cl.synthetiser(cl.texte_phrase(), cl.CFG["voix"]["voix"], f)
                if not cl.ARRET.is_set():
                    self.dire("Lecture…")
                    self.lecteur_voix = cl.Lecteur(f).jouer()
                    self.lecteur_voix.attendre(cl.ARRET.is_set)
                self.fin_test("voix", "")
            except Exception as e:
                self.fin_test("voix", f"Voix indisponible : {e}")
        en_fond(ecouter)

    def lister_musiques(self):
        self.menu_musique["values"] = [AUCUNE] + cl.musiques_dispo() + [PARCOURIR]

    def choisir_musique(self, _):
        if self.musique.get() == PARCOURIR:
            f = filedialog.askopenfilename(title="Choisir une musique", initialdir=cl.DOSSIER,
                                           filetypes=[("Audio", " ".join("*" + e for e in cl.EXTENSIONS_AUDIO))])
            self.musique.set(os.path.normpath(f) if f else AUCUNE)

    def ecouter_musique(self):
        self.arreter_apercu()
        self.reglages_actuels()
        f = cl.chemin_musique(self.musique.get()) if self.musique.get() != AUCUNE else None
        if not f:
            return
        try:
            self.apercu = cl.Lecteur(f, self.vol.get() / 100).jouer()
        except Exception as e:
            self.status.set(f"Lecture impossible : {e}")
            return
        self.debut_test("musique", "Lecture de la musique…")
        lecteur = self.apercu
        en_fond(lambda: (lecteur.fini.wait(), self.fin_test("musique", "")))

    def arreter_apercu(self):
        if self.apercu:
            self.apercu.arreter()
            self.apercu = None

    def arreter_musique(self):
        self.arreter_apercu()
        self.fin_test("musique", "")

    def arreter_voix(self):
        if self.lecteur_voix:
            self.lecteur_voix.arreter()
        self.fin_test("voix", "")

    def arreter(self):
        """Stop général : coupe tous les tests en cours. Les LED ne sont éteintes que si un test
        les utilisait (test des LED ou test complet)."""
        leds_concernees = bool(self.tests & {"leds", "clap", "rythme"})
        cl.ARRET.set()
        if leds_concernees:
            cl.ARRET_LEDS.set()
        self.arreter_apercu()
        if self.lecteur_voix:
            self.lecteur_voix.arreter()
        p = self.processus_test
        if p and p.poll() is None:
            cl.demander_arret(leds=leds_concernees)
            self.after(2500, lambda: p.poll() is None and p.terminate())
        elif "fond" in self.tests:                     # musique lancée par Runner en arrière-plan
            cl.demander_arret(leds=False)
        if leds_concernees:
            en_fond(cl.eteindre_leds)
        self.status.set("Arrêté")

        def nettoyer():
            if os.path.exists(cl.FICHIER_STOP):
                os.remove(cl.FICHIER_STOP)
            self.tests.clear()
            self.bouton_stop.pack_forget()
        self.after(3000, nettoyer)

    def activer_wifi(self):
        self.status.set("Activation du point d'accès…")

        def activer():
            ok, msg = cl.activer_point_acces()
            textes = {"ACTIVE": "Point d'accès activé ✓", "DEJA_ACTIF": "Point d'accès déjà actif ✓",
                      "PAS_INTERNET": "Pas de connexion Internet à partager"}
            self.dire(textes.get(msg, f"Échec : {msg}"))
        en_fond(activer)

    @staticmethod
    def empreinte(cfg):
        return json.dumps(cfg, sort_keys=True, ensure_ascii=False)

    def modifie(self):
        """Des réglages ont-ils changé depuis le dernier enregistrement (ou un mot de passe a-t-il
        été tapé sans être validé) ?"""
        try:
            return (self.empreinte(self.lire()) != self.sauve
                    or any(c.mdp.get() for c in getattr(self, "comptes", [])))
        except Exception:
            return False

    def fermer(self):
        if self.modifie():
            choix = messagebox.askyesnocancel("Runner", "Des réglages ont changé et ne sont pas enregistrés.\n\n"
                                                        "Les enregistrer avant de fermer ?")
            if choix is None:                        # Annuler : on reste
                return
            if choix:
                if self.enregistrer() is None:           # enregistrement refusé (comptes en double)
                    return
                self.enregistrer_mots_de_passe(verifier=False)   # la fenêtre se ferme : pas d'essai en fond
        if self.tests:
            self.arreter()
        self.destroy()


if __name__ == "__main__":
    cl.masquer_messages_bibliotheques()
    if "--recap" in sys.argv:                     # fenêtre de récap ouverte par Runner au lancement
        cl.configurer_journal("récap")
        Recap(sys.argv[sys.argv.index("--recap") + 1]).mainloop()
    else:
        cl.configurer_journal("réglages")
        Fenetre().mainloop()
