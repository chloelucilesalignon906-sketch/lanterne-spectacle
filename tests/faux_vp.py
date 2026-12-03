"""Faux Christie WU14K-M pour tester sans matériel : python3 faux_vp.py [port]"""
import re
import socket
import sys
import threading

ETAT = {"PWR": "1", "PLK+ENBL": "1", "KEN+FRNT": "0", "KEN+REAR": "1", "KEN+WIRE": "1",
        "OSD": "1", "LCB+MNZF": "1", "LCB+LOCK": "0", "BRT": "620", "CON": "500",
        "CCS": "2", "CCI": "6500", "ITP": "8", "PMT": "0", "WRP+SLCT": "1", "SIZ": "1000",
        "CLE": "0", "SOR": "0", "GAM": "0", "LOC": "1"}
VERROUILLE = {"BRT"}  # bloqué tant que PLK+ENBL = 1


def gerer(c):
    tampon = ""
    while True:
        d = c.recv(1024)
        if not d:
            return
        tampon += d.decode()
        while True:
            m = re.search(r"\(([^()]*)\)", tampon)
            if not m:
                break
            tampon = tampon[m.end():]
            cmd = m.group(1)
            if cmd.endswith("?"):
                code = cmd[:-1].strip()
                if code in ETAT:
                    v = ETAT[code]
                    c.sendall(f"({code}!{int(v):05d})".encode())
                else:
                    c.sendall(f'(65535 00000 ERR00001 "{code}: Invalid Request")'.encode())
            else:
                code, _, val = cmd.partition(" ")
                if code in VERROUILLE and ETAT["PLK+ENBL"] == "1":
                    c.sendall(f'(65535 00000 ERR00009 "{code}: Locked")'.encode())
                elif code in ETAT:
                    ETAT[code] = val.strip()
                else:
                    c.sendall(f'(65535 00000 ERR00001 "{code}: Invalid Request")'.encode())


def main(port):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", port))
    s.listen()
    while True:
        c, _ = s.accept()
        threading.Thread(target=gerer, args=(c,), daemon=True).start()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3002)
