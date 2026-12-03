import os
import sys
import threading
import time

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
sys.path.insert(0, ICI)

import faux_vp  # noqa: E402
from christie import ConnexionChristie  # noqa: E402
import reglages  # noqa: E402

threading.Thread(target=faux_vp.main, args=(13002,), daemon=True).start()
time.sleep(0.3)

with ConnexionChristie("127.0.0.1", 13002, delai=1.0) as c:
    print("alim:", reglages.etat_alimentation(c))
    ref = reglages.capturer(c)
    print("capturés:", sum(v is not None for v in ref.values()), "/", len(ref))
    p = reglages.profil_par_defaut()
    p["BRT"] = {"valeur": "500", "actif": True}
    p["LOC"] = {"valeur": "3", "actif": True}
    p["TNT"] = {"valeur": "0", "actif": True}  # inexistant sur le faux -> indispo
    t0 = time.time()
    for l in reglages.remettre(c, p):
        print(l)
    print("durée", round(time.time() - t0, 1), "s")
print("état final:", {k: faux_vp.ETAT[k] for k in ["PLK+ENBL", "KEN+FRNT", "LCB+MNZF", "BRT", "ITP", "WRP+SLCT", "LOC"]})
