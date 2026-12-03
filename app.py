"""Reset VP Christie — remet les réglages maison sur un Christie série M."""
import os
import sys

from PySide6.QtCore import Qt, QThread, Signal, QStandardPaths
from PySide6.QtGui import QColor, QFont, QKeySequence, QShortcut, QIcon
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QMainWindow, QMessageBox, QPushButton, QSpinBox,
    QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from christie import ConnexionChristie, ErreurVP, PORT_DEFAUT
import reglages

NOM_APPLI = "Reset VP Christie"

VERT, ROUGE, ORANGE, GRIS = "#2ecc71", "#e74c3c", "#f39c12", "#5a6270"
RESULTATS = {
    "ok": ("✔  Déjà bon", VERT),
    "corrige": ("🔧  Corrigé", "#3fa9f5"),
    "echec": ("✖  Échec", ROUGE),
    "indispo": ("—  Non dispo", ORANGE),
}

STYLE = """
QWidget { background: #15181d; color: #e8ecf1; font-size: 14px; }
QTabWidget::pane { border: 1px solid #2a2f38; border-radius: 8px; }
QTabBar::tab { background: #1d2128; padding: 10px 22px; margin-right: 4px;
               border-top-left-radius: 8px; border-top-right-radius: 8px; color: #9aa4b2; }
QTabBar::tab:selected { background: #262b34; color: #ffffff; }
QComboBox, QSpinBox { background: #1f242c; border: 1px solid #343b47; border-radius: 8px;
                      padding: 8px 10px; font-size: 18px; }
QPushButton { background: #2a313c; border: none; border-radius: 10px; padding: 12px 18px;
              font-weight: 600; }
QPushButton:hover { background: #343d4a; }
QPushButton:disabled { color: #5d6573; background: #20252d; }
QPushButton#principal { background: #1f8f4e; font-size: 18px; padding: 16px 28px; }
QPushButton#principal:hover { background: #24a85b; }
QPushButton#principal:disabled { background: #1e3a2a; color: #6c8a78; }
QTableWidget { background: #1a1e24; alternate-background-color: #1e232a; gridline-color: #262b33;
               border: none; selection-background-color: #2c3e55; }
QHeaderView::section { background: #20252d; color: #9aa4b2; border: none; padding: 8px;
                       font-weight: 600; }
QCheckBox::indicator { width: 20px; height: 20px; }
QLabel#titre { font-size: 22px; font-weight: 700; }
QLabel#etat { font-size: 17px; font-weight: 600; }
QLabel#discret { color: #8b95a3; }
"""


def chemin_config():
    base = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
    return os.path.join(base or os.path.expanduser("~"), "profil-maison.json")


def ressource(nom):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, nom)


class Travail(QThread):
    """Exécute une action sur le VP sans figer la fenêtre."""
    ligne = Signal(tuple)
    fini = Signal(object)
    erreur = Signal(str)

    def __init__(self, ip, port, action, profil=None):
        super().__init__()
        self.ip, self.port, self.action, self.profil = ip, port, action, profil

    def run(self):
        try:
            with ConnexionChristie(self.ip, self.port) as c:
                allume, texte_alim = reglages.etat_alimentation(c)
                if self.action == "tester":
                    self.fini.emit({"alim": texte_alim, "allume": allume})
                elif self.action == "capturer":
                    res = reglages.capturer(c, lambda *a: self.ligne.emit(a))
                    self.fini.emit({"alim": texte_alim, "allume": allume, "capture": res})
                else:
                    bilan = reglages.remettre(c, self.profil, lambda *a: self.ligne.emit(a))
                    self.fini.emit({"alim": texte_alim, "allume": allume, "bilan": bilan})
        except ErreurVP as e:
            self.erreur.emit(str(e))
        except Exception as e:  # sécurité : jamais de plantage silencieux
            self.erreur.emit(f"Erreur inattendue : {e}")


class Voyant(QLabel):
    def __init__(self):
        super().__init__()
        self.setFixedSize(22, 22)
        self.couleur(GRIS)

    def couleur(self, c):
        self.setStyleSheet(f"background:{c}; border-radius:11px;")


class Fenetre(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(NOM_APPLI)
        self.resize(980, 720)
        self.travail = None
        self.config = chemin_config()
        self.profil, self.ips, self.modele = reglages.charger(self.config)

        central = QWidget()
        self.setCentralWidget(central)
        racine = QVBoxLayout(central)
        racine.setContentsMargins(20, 18, 20, 18)
        racine.setSpacing(14)

        # --- en-tête : IP + boutons --------------------------------------
        titre = QLabel("Remise aux réglages maison — Christie série M")
        titre.setObjectName("titre")
        racine.addWidget(titre)

        ligne_ip = QHBoxLayout()
        ligne_ip.addWidget(QLabel("Adresse IP du VP :"))
        self.champ_ip = QComboBox()
        self.champ_ip.setEditable(True)
        self.champ_ip.addItems(self.ips)
        self.champ_ip.setMinimumWidth(240)
        self.champ_ip.lineEdit().setPlaceholderText("ex. 192.168.0.50")
        self.champ_ip.lineEdit().returnPressed.connect(self.lancer_remise)
        ligne_ip.addWidget(self.champ_ip)
        ligne_ip.addWidget(QLabel("Port :"))
        self.champ_port = QSpinBox()
        self.champ_port.setRange(1, 65535)
        self.champ_port.setValue(PORT_DEFAUT)
        ligne_ip.addWidget(self.champ_port)
        self.bt_tester = QPushButton("Tester la connexion")
        self.bt_tester.clicked.connect(self.lancer_test)
        ligne_ip.addWidget(self.bt_tester)
        ligne_ip.addStretch(1)
        self.bt_remise = QPushButton("Remettre à zéro")
        self.bt_remise.setObjectName("principal")
        self.bt_remise.setToolTip("Raccourci : Entrée dans le champ IP, ou Ctrl/Cmd + R")
        self.bt_remise.clicked.connect(self.lancer_remise)
        ligne_ip.addWidget(self.bt_remise)
        racine.addLayout(ligne_ip)

        # --- bandeau d'état --------------------------------------------------
        cadre = QFrame()
        cadre.setStyleSheet("QFrame { background:#1d2128; border-radius:10px; }")
        l_etat = QHBoxLayout(cadre)
        l_etat.setContentsMargins(14, 10, 14, 10)
        self.voyant = Voyant()
        l_etat.addWidget(self.voyant)
        self.etat = QLabel("Branche le VP en RJ45, tape son adresse IP et clique sur « Remettre à zéro ».")
        self.etat.setObjectName("etat")
        self.etat.setWordWrap(True)
        l_etat.addWidget(self.etat, 1)
        racine.addWidget(cadre)

        # --- onglets ---------------------------------------------------------
        self.onglets = QTabWidget()
        racine.addWidget(self.onglets, 1)
        self.onglets.addTab(self._onglet_rapport(), "Rapport")
        self.onglets.addTab(self._onglet_profil(), "Réglages maison")

        QShortcut(QKeySequence("Ctrl+R"), self, activated=self.lancer_remise)

        if not os.path.exists(self.config):
            self.etat.setText("Premier lancement : branche un VP bien réglé et va dans « Réglages maison » "
                              "pour capturer ta référence. Les réglages de base (télécommande, zoom/focus "
                              "motorisés, menus déverrouillés…) sont déjà prêts.")

    # ---------------------------------------------------------------------
    def _onglet_rapport(self):
        w = QWidget()
        l = QVBoxLayout(w)
        self.resume = QLabel("")
        self.resume.setObjectName("etat")
        l.addWidget(self.resume)
        self.table_rapport = QTableWidget(0, 4)
        self.table_rapport.setHorizontalHeaderLabels(["Réglage", "Trouvé", "Attendu", "Résultat"])
        self._regler_table(self.table_rapport, [QHeaderView.Stretch, QHeaderView.ResizeToContents,
                                                QHeaderView.ResizeToContents, QHeaderView.ResizeToContents])
        l.addWidget(self.table_rapport)
        return w

    def _onglet_profil(self):
        w = QWidget()
        l = QVBoxLayout(w)
        aide = QLabel("Coche les réglages à remettre à chaque fois. « Capturer » lit tous les réglages "
                      "d'un VP bien réglé (l'IP du haut) et les garde comme référence. "
                      "Tu peux aussi corriger une valeur à la main (double-clic).")
        aide.setObjectName("discret")
        aide.setWordWrap(True)
        l.addWidget(aide)

        boutons = QHBoxLayout()
        self.bt_capturer = QPushButton("Capturer depuis le VP de référence")
        self.bt_capturer.clicked.connect(self.lancer_capture)
        boutons.addWidget(self.bt_capturer)
        bt_exp = QPushButton("Exporter…")
        bt_exp.clicked.connect(self.exporter)
        boutons.addWidget(bt_exp)
        bt_imp = QPushButton("Importer…")
        bt_imp.clicked.connect(self.importer)
        boutons.addWidget(bt_imp)
        bt_def = QPushButton("Revenir aux réglages de base")
        bt_def.clicked.connect(self.reinitialiser_profil)
        boutons.addWidget(bt_def)
        boutons.addStretch(1)
        l.addLayout(boutons)

        self.table_profil = QTableWidget(0, 4)
        self.table_profil.setHorizontalHeaderLabels(["", "Réglage", "Catégorie", "Valeur maison"])
        self._regler_table(self.table_profil, [QHeaderView.ResizeToContents, QHeaderView.Stretch,
                                               QHeaderView.ResizeToContents, QHeaderView.ResizeToContents])
        self.table_profil.itemChanged.connect(self._profil_modifie)
        l.addWidget(self.table_profil)
        self._remplir_profil()
        return w

    def _regler_table(self, t, modes):
        t.verticalHeader().setVisible(False)
        t.setAlternatingRowColors(True)
        t.setSelectionBehavior(QTableWidget.SelectRows)
        t.verticalHeader().setDefaultSectionSize(34)
        for i, m in enumerate(modes):
            t.horizontalHeader().setSectionResizeMode(i, m)

    def _remplir_profil(self):
        t = self.table_profil
        t.blockSignals(True)
        t.setRowCount(0)
        for code, lib, groupe, _v in reglages.CATALOGUE:
            info = self.profil[code]
            r = t.rowCount()
            t.insertRow(r)
            coche = QTableWidgetItem()
            coche.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            coche.setCheckState(Qt.Checked if info["actif"] else Qt.Unchecked)
            coche.setData(Qt.UserRole, code)
            t.setItem(r, 0, coche)
            it = QTableWidgetItem(lib)
            it.setFlags(Qt.ItemIsEnabled)
            it.setToolTip(f"Commande Christie : {code}")
            t.setItem(r, 1, it)
            it = QTableWidgetItem(groupe)
            it.setFlags(Qt.ItemIsEnabled)
            it.setForeground(QColor("#8b95a3"))
            t.setItem(r, 2, it)
            v = info["valeur"]
            it = QTableWidgetItem("" if v is None else str(v))
            if v is None:
                it.setToolTip("Pas encore de valeur : capture un VP de référence")
            t.setItem(r, 3, it)
        t.blockSignals(False)

    def _profil_modifie(self, item):
        r = item.row()
        code = self.table_profil.item(r, 0).data(Qt.UserRole)
        if item.column() == 0:
            self.profil[code]["actif"] = item.checkState() == Qt.Checked
        elif item.column() == 3:
            txt = item.text().strip()
            self.profil[code]["valeur"] = txt or None
        self._sauver()

    def _sauver(self):
        try:
            reglages.enregistrer(self.config, self.profil, self.ips, self.modele)
        except OSError as e:
            self.etat.setText(f"Impossible d'enregistrer le profil : {e}")

    # --- actions ----------------------------------------------------------
    def _ip(self):
        ip = self.champ_ip.currentText().strip()
        if not ip:
            self._etat(ORANGE, "Tape d'abord l'adresse IP du vidéoprojecteur.")
            self.champ_ip.setFocus()
            return None
        return ip

    def _occupe(self, oui):
        for b in (self.bt_remise, self.bt_tester, self.bt_capturer):
            b.setEnabled(not oui)

    def _etat(self, couleur, texte):
        self.voyant.couleur(couleur)
        self.etat.setText(texte)

    def _memoriser_ip(self, ip):
        if ip in self.ips:
            self.ips.remove(ip)
        self.ips.insert(0, ip)
        self.ips = self.ips[:12]
        self.champ_ip.blockSignals(True)
        self.champ_ip.clear()
        self.champ_ip.addItems(self.ips)
        self.champ_ip.setCurrentText(ip)
        self.champ_ip.blockSignals(False)
        self._sauver()

    def _demarrer(self, action, texte):
        if self.travail and self.travail.isRunning():
            return
        ip = self._ip()
        if not ip:
            return
        self._occupe(True)
        self._etat(GRIS, texte)
        self.travail = Travail(ip, self.champ_port.value(), action, dict(self.profil))
        self.travail.erreur.connect(self._erreur)
        return self.travail

    def lancer_test(self):
        t = self._demarrer("tester", "Connexion au vidéoprojecteur…")
        if not t:
            return
        ip = t.ip

        def ok(res):
            self._occupe(False)
            self._memoriser_ip(ip)
            c = VERT if res["allume"] else ORANGE
            self._etat(c, f"VP {ip} joignable — {res['alim']}.")
        t.fini.connect(ok)
        t.start()

    def lancer_remise(self):
        actifs = [c for c, i in self.profil.items() if i["actif"] and i["valeur"] is not None]
        if not actifs:
            self._etat(ORANGE, "Aucun réglage coché dans « Réglages maison ».")
            return
        t = self._demarrer("remettre", "Remise à zéro en cours…")
        if not t:
            return
        ip = t.ip
        self.onglets.setCurrentIndex(0)
        self.table_rapport.setRowCount(0)
        self.resume.setText("")
        t.ligne.connect(self._ligne_rapport)

        def fin(res):
            self._occupe(False)
            self._memoriser_ip(ip)
            bilan = res["bilan"]
            n = {k: sum(1 for b in bilan if b[4] == k) for k in RESULTATS}
            self.resume.setText(f"{n['ok']} déjà bons · {n['corrige']} corrigés · "
                                f"{n['echec']} échecs · {n['indispo']} non disponibles")
            if n["echec"]:
                self._etat(ROUGE, f"VP {ip} : {n['echec']} réglage(s) n'ont pas pu être remis. Voir le rapport.")
            elif not res["allume"]:
                self._etat(ORANGE, f"VP {ip} {res['alim']} : les réglages d'image et de couleur ne se "
                                   "corrigent que VP allumé. Allume-le et relance.")
            elif n["indispo"]:
                self._etat(ORANGE, f"VP {ip} remis en ordre, mais certains réglages ne sont pas "
                                   "disponibles sur ce modèle.")
            else:
                self._etat(VERT, f"VP {ip} remis aux réglages maison ({n['corrige']} corrigés).")
        t.fini.connect(fin)
        t.start()

    def _ligne_rapport(self, l):
        _code, lib, trouve, attendu, resultat, detail = l
        t = self.table_rapport
        r = t.rowCount()
        t.insertRow(r)
        texte, couleur = RESULTATS.get(resultat, (resultat, GRIS))
        cells = [lib, "" if trouve is None else str(trouve), str(attendu), texte]
        for i, c in enumerate(cells):
            it = QTableWidgetItem(c)
            it.setFlags(Qt.ItemIsEnabled)
            if i == 3:
                it.setForeground(QColor(couleur))
                f = QFont()
                f.setBold(True)
                it.setFont(f)
            if detail:
                it.setToolTip(detail)
            t.setItem(r, i, it)
        t.scrollToBottom()

    def lancer_capture(self):
        ip = self._ip()
        if not ip:
            return
        rep = QMessageBox.question(
            self, "Capturer la référence",
            f"Lire tous les réglages du VP {ip} et les garder comme réglages maison ?\n\n"
            "Le VP doit être allumé et parfaitement réglé.")
        if rep != QMessageBox.Yes:
            return
        t = self._demarrer("capturer", "Lecture des réglages du VP de référence…")
        if not t:
            return

        def fin(res):
            self._occupe(False)
            self._memoriser_ip(ip)
            if not res["allume"]:
                self._etat(ORANGE, f"VP {ip} {res['alim']} : allume-le avant de capturer, sinon "
                                   "les réglages d'image ne sont pas lisibles. Rien n'a été changé.")
                return
            lus = 0
            for code, v in res["capture"].items():
                if v is not None:
                    self.profil[code] = {"valeur": v, "actif": True}
                    lus += 1
            self._sauver()
            self._remplir_profil()
            self.onglets.setCurrentIndex(1)
            self._etat(VERT, f"Référence capturée depuis {ip} : {lus} réglages enregistrés.")
        t.fini.connect(fin)
        t.start()

    def _erreur(self, msg):
        self._occupe(False)
        self._etat(ROUGE, f"{msg}. Vérifie le câble RJ45, l'adresse IP et que ton ordi est "
                          "sur le même réseau que le VP.")

    def exporter(self):
        chemin, _ = QFileDialog.getSaveFileName(self, "Exporter les réglages maison",
                                                "reglages-maison-christie.json", "Réglages (*.json)")
        if chemin:
            reglages.enregistrer(chemin, self.profil, [], self.modele)
            self._etat(VERT, f"Réglages exportés : {os.path.basename(chemin)}")

    def importer(self):
        chemin, _ = QFileDialog.getOpenFileName(self, "Importer des réglages maison", "",
                                                "Réglages (*.json)")
        if chemin:
            profil, _ips, _m = reglages.charger(chemin)
            self.profil = profil
            self._sauver()
            self._remplir_profil()
            self._etat(VERT, f"Réglages importés depuis {os.path.basename(chemin)}")

    def reinitialiser_profil(self):
        rep = QMessageBox.question(self, "Réglages de base",
                                   "Effacer ta référence capturée et revenir aux réglages de base ?")
        if rep == QMessageBox.Yes:
            self.profil = reglages.profil_par_defaut()
            self._sauver()
            self._remplir_profil()


def main():
    QApplication.setApplicationName(NOM_APPLI)
    QApplication.setOrganizationName("Laplacette")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    icone = ressource("icone.png")
    if os.path.exists(icone):
        app.setWindowIcon(QIcon(icone))
    f = Fenetre()
    f.show()
    if "--autotest" in sys.argv:
        from PySide6.QtCore import QTimer
        QTimer.singleShot(2000, app.quit)
        app.exec()
        print("AUTOTEST OK")
        return
    sys.exit(app.exec())


def journal_plantage():
    """En cas de plantage, écrit l'erreur dans un fichier à côté du profil."""
    import traceback
    texte = traceback.format_exc()
    print(texte, file=sys.stderr)
    try:
        dossier = os.path.join(os.path.expanduser("~"), "Reset VP Christie - erreur.txt")
        with open(dossier, "w", encoding="utf-8") as f:
            f.write(texte)
    except OSError:
        pass


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        journal_plantage()
        sys.exit(1)
