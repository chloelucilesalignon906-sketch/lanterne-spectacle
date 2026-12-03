"""Catalogue des réglages vérifiés et remis en place sur les Christie série M,
plus la logique « capturer la référence » et « remettre à zéro »."""
import json
import os

from christie import ErreurVP, normaliser, pareil

# (code, libellé, groupe, valeur maison par défaut ou None = à capturer)
# Les codes sont ceux de la doc Christie « M Series Serial API Commands ».
CATALOGUE = [
    # Accès / télécommande — en premier : un verrouillage peut bloquer le reste
    ("PLK+ENBL", "Verrouillages utilisateur (menus bloqués)", "Télécommande et accès", "0"),
    ("KEN+FRNT", "Capteur télécommande avant", "Télécommande et accès", "1"),
    ("KEN+REAR", "Capteur télécommande arrière", "Télécommande et accès", "1"),
    ("KEN+WIRE", "Prise télécommande filaire", "Télécommande et accès", "1"),
    ("OSD", "Menus affichés à l'écran", "Télécommande et accès", "1"),
    ("OST", "Transparence des menus", "Télécommande et accès", None),
    ("MFT", "Taille de police des menus", "Télécommande et accès", None),
    ("LOC", "Langue des menus", "Télécommande et accès", None),

    # Optique
    ("LCB+MNZF", "Zoom et focus motorisés (pas en manuel)", "Optique", "0"),
    ("LCB+LOCK", "Moteurs d'optique déverrouillés", "Optique", "0"),
    ("LCB+APWR", "Recalage de l'optique à l'allumage", "Optique", None),
    ("LCB+ANEW", "Calibrage auto d'une nouvelle optique", "Optique", None),

    # Couleur et image
    ("CCS", "Mode couleur", "Couleur et image", None),
    ("CCI", "Température de couleur", "Couleur et image", None),
    ("BRT", "Luminosité", "Couleur et image", None),
    ("CON", "Contraste", "Couleur et image", None),
    ("CLR", "Saturation", "Couleur et image", None),
    ("TNT", "Teinte", "Couleur et image", None),
    ("GAM", "Gamma", "Couleur et image", None),
    ("BGC", "Courbe de gamma", "Couleur et image", None),
    ("RDD", "Gain rouge", "Couleur et image", None),
    ("GND", "Gain vert", "Couleur et image", None),
    ("BLD", "Gain bleu", "Couleur et image", None),
    ("RDB", "Niveau de noir rouge", "Couleur et image", None),
    ("GNB", "Niveau de noir vert", "Couleur et image", None),
    ("BLB", "Niveau de noir bleu", "Couleur et image", None),
    ("CLE", "Couleurs actives (filtre R/V/B)", "Couleur et image", "0"),

    # Géométrie
    ("WRP+SLCT", "Keystone / déformation désactivés", "Géométrie", "0"),
    ("SOR", "Orientation (face, rétro, plafond)", "Géométrie", None),
    ("SZP", "Mise à l'échelle de l'image", "Géométrie", None),
    ("SIZ", "Taille de l'image (1000 = 100 %)", "Géométrie", "1000"),

    # Lampe
    ("LPM", "Mode lampe", "Lampe", None),
    ("LOP", "Lampes utilisées", "Lampe", None),

    # Divers
    ("ITP", "Mire de test coupée", "Divers", "0"),
    ("PMT", "Image non coupée (mute)", "Divers", "0"),
    ("SPS", "Logo de démarrage", "Divers", None),
    ("AIC", "Recherche automatique d'entrée", "Divers", None),
]

CODES_ELECTRONIQUE = {"GAM", "SOR", "CCS", "CCI", "BRT", "CON", "CLR", "TNT",
                      "BGC", "RDD", "GND", "BLD", "RDB", "GNB", "BLB", "CLE",
                      "SZP", "SIZ", "ITP", "PMT", "WRP+SLCT"}


def profil_par_defaut():
    """Profil maison de départ : seuls les réglages sûrs sont cochés."""
    p = {}
    for code, _lib, _grp, val in CATALOGUE:
        p[code] = {"valeur": val, "actif": val is not None}
    return p


def libelle(code):
    for c, lib, _g, _v in CATALOGUE:
        if c == code:
            return lib
    return code


# --- enregistrement du profil ---------------------------------------------
def charger(chemin):
    base = profil_par_defaut()
    try:
        with open(chemin, encoding="utf-8") as f:
            data = json.load(f)
        for code, info in data.get("reglages", {}).items():
            if code in base:
                base[code] = {"valeur": info.get("valeur"), "actif": bool(info.get("actif"))}
        return base, data.get("ips", []), data.get("modele", "")
    except (OSError, ValueError):
        return base, [], ""


def enregistrer(chemin, profil, ips, modele=""):
    os.makedirs(os.path.dirname(chemin) or ".", exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump({"version": 1, "modele": modele, "ips": ips, "reglages": profil},
                  f, ensure_ascii=False, indent=2)


# --- actions ----------------------------------------------------------------
def capturer(conn, signaler=lambda *a: None):
    """Lit tous les réglages du catalogue sur un VP de référence.
    Renvoie {code: valeur ou None si indisponible}."""
    res = {}
    for code, lib, _g, _v in CATALOGUE:
        try:
            v = normaliser(conn.lire(code))
            res[code] = v
            signaler(code, lib, v, "lu")
        except ErreurVP as e:
            res[code] = None
            signaler(code, lib, None, f"indisponible : {e}")
    return res


# résultats possibles : "ok", "corrige", "echec", "indispo", "ignore"
def remettre(conn, profil, signaler=lambda *a: None):
    """Pour chaque réglage coché : lit, corrige si besoin, relit pour vérifier.
    signaler(code, libellé, trouvé, attendu, résultat, détail)."""
    bilan = []
    for code, lib, _g, _v in CATALOGUE:
        info = profil.get(code, {})
        attendu = info.get("valeur")
        if not info.get("actif") or attendu is None:
            continue
        trouve, resultat, detail = None, "", ""
        try:
            trouve = normaliser(conn.lire(code))
        except ErreurVP as e:
            resultat, detail = "indispo", str(e)
        if not resultat:
            if pareil(trouve, attendu):
                resultat = "ok"
            else:
                try:
                    conn.ecrire(code, attendu)
                    verif = None
                    for _ in range(3):
                        try:
                            verif = normaliser(conn.lire(code))
                        except ErreurVP:
                            verif = None
                        if pareil(verif, attendu):
                            break
                    if pareil(verif, attendu):
                        resultat = "corrige"
                    else:
                        resultat, detail = "echec", f"relu : {verif}"
                except ErreurVP as e:
                    resultat, detail = "echec", str(e)
        ligne = (code, lib, trouve, attendu, resultat, detail)
        bilan.append(ligne)
        signaler(*ligne)
    return bilan


def etat_alimentation(conn):
    """Renvoie (allume: bool|None, texte)."""
    try:
        v = normaliser(conn.lire("PWR"))
    except ErreurVP:
        return None, "inconnu"
    textes = {"0": "en veille", "1": "allumé", "10": "en refroidissement",
              "11": "en chauffe"}
    return v == "1", textes.get(v, f"état {v}")
