"""Dialogue avec un vidéoprojecteur Christie série M (WU14K-M, etc.)
via le protocole série Christie sur Ethernet (TCP, port 3002).

Format : réglage  -> (BRT 500)
         lecture  -> (BRT?)   réponse (BRT!00500) ou (BRT!00500 "Brightness")
         erreur   -> (65535 00000 ERR00005 "...")
"""
import re
import socket
import time

PORT_DEFAUT = 3002


class ErreurVP(Exception):
    pass


class ConnexionChristie:
    def __init__(self, ip, port=PORT_DEFAUT, delai=2.5):
        self.ip = ip
        self.port = port
        self.delai = delai
        self.sock = None
        self.tampon = ""

    # --- connexion -------------------------------------------------------
    def ouvrir(self):
        try:
            self.sock = socket.create_connection((self.ip, self.port), timeout=4)
        except OSError as e:
            raise ErreurVP(f"Impossible de joindre {self.ip}:{self.port} ({e})")
        self.sock.settimeout(0.2)
        self._vider()

    def fermer(self):
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
        self.sock = None

    def __enter__(self):
        self.ouvrir()
        return self

    def __exit__(self, *a):
        self.fermer()

    # --- bas niveau ------------------------------------------------------
    def _vider(self):
        """Jette ce que le VP aurait envoyé spontanément."""
        fin = time.time() + 0.3
        while time.time() < fin:
            try:
                d = self.sock.recv(4096)
                if not d:
                    break
            except socket.timeout:
                break
            except OSError:
                break
        self.tampon = ""

    def _envoyer(self, texte):
        try:
            self.sock.sendall(texte.encode("ascii"))
        except OSError as e:
            raise ErreurVP(f"Connexion perdue ({e})")

    def _messages(self, attente):
        """Lit des messages complets (...) pendant 'attente' secondes max.
        Renvoie au fil de l'eau (générateur)."""
        fin = time.time() + attente
        while time.time() < fin:
            while True:
                m = re.search(r"\(([^()]*)\)", self.tampon)
                if not m:
                    break
                self.tampon = self.tampon[m.end():]
                yield m.group(1).strip()
            try:
                d = self.sock.recv(4096)
                if not d:
                    raise ErreurVP("Le vidéoprojecteur a fermé la connexion")
                self.tampon += d.decode("ascii", "replace")
            except socket.timeout:
                continue
            except OSError as e:
                raise ErreurVP(f"Connexion perdue ({e})")

    # --- haut niveau -----------------------------------------------------
    def lire(self, code):
        """Renvoie la valeur (texte) d'un réglage, ou lève ErreurVP."""
        self._envoyer(f"({code}?)")
        code_maj = code.upper()
        for msg in self._messages(self.delai):
            if "ERR" in msg and msg.split()[0].isdigit():
                raise ErreurVP(_texte_erreur(msg))
            if "!" in msg:
                tete, reste = msg.split("!", 1)
                if tete.strip().upper().lstrip("0123456789 ") == code_maj:
                    return _premiere_valeur(reste)
        raise ErreurVP("Pas de réponse")

    def ecrire(self, code, valeur):
        """Envoie un réglage. Remonte une erreur si le VP en renvoie une."""
        if valeur is None or valeur == "":
            self._envoyer(f"({code})")
        else:
            self._envoyer(f"({code} {valeur})")
        for msg in self._messages(0.4):
            if "ERR" in msg and msg.split()[0].isdigit():
                raise ErreurVP(_texte_erreur(msg))


def _premiere_valeur(reste):
    reste = reste.strip()
    if reste.startswith('"'):
        m = re.match(r'"([^"]*)"', reste)
        return m.group(1) if m else reste
    return reste.split()[0] if reste else ""


def _texte_erreur(msg):
    m = re.search(r'"([^"]*)"', msg)
    return m.group(1) if m else msg


def normaliser(v):
    """'00500' -> '500', '-0100' -> '-100' ; le reste tel quel."""
    if v is None:
        return None
    s = str(v).strip()
    if re.fullmatch(r"[+-]?\d+", s):
        return str(int(s))
    return s


def pareil(a, b):
    return normaliser(a) == normaliser(b)
