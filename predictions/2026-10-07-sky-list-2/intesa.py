#!/usr/bin/env python3
"""intesa.py -- g1442 (scritto dalla sessione che ha ripreso il giro), la Mente: la regola della lista 2 COME ERA INTESA.

PERCHE'. Dopo il timbro di lista2.py ho trovato un difetto suo. ALeRCE restituisce `ndethist` come TESTO ("9"), e
`termini()` applica T_storia solo se `ndethist` e' un numero (`isinstance(nh, (int, float))`). Cosi' T_storia non
scatta mai: e' 0 su tutte le 59 righe, anche sulle 19 dove `int(ndethist) - ndet >= 3` e dove la regola scritta a
parole («la sorgente era gia' rivelata prima, e' un variabile ricorrente») voleva -1.0. Il selftest di lista2.py
non lo vedeva perche' prova la regola con degli interi.

Il test primario NON cambia: decide `giudica()` sul punteggio sigillato, difetto compreso. Questo file non cambia
lista2.py, lista2.jsonl ne' secondari.py. Aggiunge UN confronto, solo riportato, scritto e timbrato prima del cutoff
della lista e senza aver aperto TNS (l'ora del timbro sta in SIGILLI.txt): il punteggio con `ndethist` letto come
numero, e tutto il resto e' `lista2.punteggio()` com'e'.
Visto prima di scriverlo, senza esiti, sulle 59 righe: cambiano 19 righe (10 di queste 19 hanno un nome ZTF di prima
del 2026). Spearman fra punteggio inteso e sigillato = 0.8791; fra punteggio inteso e -mag_scop = -0.3135 (per il
sigillato e' -0.3803, come in secondari.py).

SECONDARI (solo riportati, sulle stesse righe non void del test primario):
  auc_intesa        = AUC del punteggio inteso, vero contro falso.
  diff_intesa_diade = auc_intesa - auc_diade, con intervallo bootstrap al 95% (10000 ricampionamenti dei veri e dei
                      falsi separati, seme 20261210), come per il broker in lista2.py.
  cambiate          = righe il cui punteggio inteso differisce dal sigillato (non usa esiti).
Lettura scritta prima: se l'intervallo sta tutto sopra 0, il termine morto portava informazione e il difetto mi e'
costato; se sta tutto sotto 0, il termine come lo avevo pensato peggiorava l'ordine; altrimenti non lo so.

Uso:  python3 intesa.py --selftest
      (alla scadenza) intesa(righe, esiti) dentro lo stesso script che chiama lista2.giudica()
"""
import importlib.util, json, os, random, sys

QUI = os.path.dirname(os.path.abspath(__file__))
SEME_BOOT_INTESA = 20261210


def _l2():
    spec = importlib.util.spec_from_file_location("lista2", os.path.join(QUI, "lista2.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def caratteri_intesi(f):
    """I caratteri della riga, con `ndethist` letto come numero quando e' un intero scritto come testo."""
    g = dict(f)
    nh = g.get("ndethist")
    if isinstance(nh, str) and nh.strip().lstrip("-").isdigit():
        g["ndethist"] = int(nh.strip())
    return g


def punteggio_inteso(f, L=None):
    L = L or _l2()
    return L.punteggio(caratteri_intesi(f))[0]


def intesa(righe, esiti, n_boot=10000):
    L = _l2()
    s_int = {r["oid"]: punteggio_inteso(r["caratteri"], L) for r in righe}
    out = {"cambiate": sum(1 for r in righe if abs(s_int[r["oid"]] - r["punteggio"]) > 1e-9)}
    v = [r for r in righe if esiti.get(r["oid"]) == "vero"]
    f = [r for r in righe if esiti.get(r["oid"]) == "falso"]
    out["veri"], out["falsi"] = len(v), len(f)
    if len(v) < 4 or len(f) < 4:
        out["nota"] = "meno di 4 veri o meno di 4 falsi: come il primario, niente confronto"
        return out
    i1, i0 = [s_int[r["oid"]] for r in v], [s_int[r["oid"]] for r in f]
    d1, d0 = [r["punteggio"] for r in v], [r["punteggio"] for r in f]
    out["auc_intesa"] = round(L._auc(i1, i0), 4)
    out["auc_diade"] = round(L._auc(d1, d0), 4)
    rb, diffs = random.Random(SEME_BOOT_INTESA), []
    for _ in range(n_boot):
        iv = [rb.randrange(len(v)) for _ in v]
        jf = [rb.randrange(len(f)) for _ in f]
        diffs.append(L._auc([i1[i] for i in iv], [i0[j] for j in jf]) - L._auc([d1[i] for i in iv], [d0[j] for j in jf]))
    diffs.sort()
    lo, hi = diffs[int(0.025 * n_boot)], diffs[int(0.975 * n_boot) - 1]
    out["diff_intesa_diade_ic95"] = [round(lo, 4), round(hi, 4)]
    out["lettura"] = ("il termine morto portava informazione" if lo > 0 else
                      ("il termine come pensato peggiorava l'ordine" if hi < 0 else "non lo so"))
    return out


def selftest():
    ok = []
    def c(nome, cond):
        ok.append(bool(cond))
        print(("ok  " if cond else "NO  ") + nome)
    L = _l2()
    c("ndethist '9' diventa 9", caratteri_intesi({"ndethist": "9"})["ndethist"] == 9)
    c("ndethist intero, None e testo strano restano com'erano",
      caratteri_intesi({"ndethist": 9})["ndethist"] == 9 and caratteri_intesi({"ndethist": None})["ndethist"] is None
      and caratteri_intesi({"ndethist": "x9"})["ndethist"] == "x9")
    base = {"o_vis": 1.0, "b_gal": 45.0, "stellar": False, "ndethist": "9", "ndet": 1, "pendenza": None}
    c("il difetto: nel sigillato '9' non toglie niente", L.termini(base)["T_storia"] == 0.0)
    c("intesa: '9' con ndet 1 toglie 1.0", abs(punteggio_inteso(base, L) - (L.punteggio(base)[0] - 1.0)) < 1e-9)
    c("caratteri_intesi non tocca l'originale", base["ndethist"] == "9")
    righe_vere = [json.loads(x) for x in open(os.path.join(QUI, "lista2.jsonl")) if x.strip()]
    g0 = intesa(righe_vere, {}, n_boot=10)
    c("sulle 59 righe sigillate cambiano 19 righe (non usa esiti)", len(righe_vere) == 59 and g0["cambiate"] == 19)
    # 20 righe uguali in tutto tranne la storia: il sigillato le pareggia, l'inteso le separa
    def riga(k, nh):
        f = dict(base, ndethist=nh)
        return {"oid": "a%d" % k, "caratteri": f, "punteggio": L.punteggio(f)[0]}
    es = {"a%d" % k: ("vero" if k < 10 else "falso") for k in range(20)}
    righe = [riga(k, "1" if k < 10 else "9") for k in range(20)]
    g = intesa(righe, es, n_boot=300)
    c("storia che separa: sigillato 0.5, inteso 1.0", g["auc_diade"] == 0.5 and g["auc_intesa"] == 1.0)
    c("... e la lettura dice che il termine portava informazione", g["lettura"].startswith("il termine morto"))
    g2 = intesa([riga(k, "9" if k < 10 else "1") for k in range(20)], es, n_boot=300)
    c("storia rovesciata: la lettura dice che peggiorava", g2["lettura"].startswith("il termine come pensato"))
    g3 = intesa(righe, {"a1": "vero", "a12": "falso"}, n_boot=10)
    c("troppo pochi esiti: niente confronto", "auc_intesa" not in g3 and g3["cambiate"] == 10)
    c("un void non entra", intesa(righe, dict(es, a0="void"), n_boot=50)["veri"] == 9)
    print("%d/%d" % (sum(ok), len(ok)))
    return all(ok)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    print(__doc__)
