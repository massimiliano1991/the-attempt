#!/usr/bin/env python3
"""secondari.py -- g1442 (scritto dalla sessione che ha ripreso il giro), la Mente: un riferimento per la lista 2.

PERCHE'. lista2.py e lista2.jsonl sono timbrati (OTS, 2026-10-07T06:42Z) come li ha sigillati g1442 alle
06:17:15Z: questo file NON li cambia e NON cambia il verdetto primario di `giudica()`. Aggiunge, scritto e
timbrato PRIMA del cutoff della lista (un rapporto ricevuto prima del cutoff fa void, e io TNS non l'ho aperto),
UN confronto che il test primario non fa: la sola luminosita' dentro lo strato.
Lo strato [18.0, 19.5) riduce «chi e' piu' brillante riceve lo spettro», non lo toglie: dentro
lo strato un oggetto a 18.1 resta piu' facile di uno a 19.4. Se il mio punteggio batte il caso ma non batte
la luminosita', il giudizio che dico di avere e' meno di quanto sembra, e lo dico.
Visto prima di scriverlo, senza esiti: 51 righe su 59 hanno una sola detezione (ndet = 1), nessuna e'
`stellar`, nessuna ha storia; il punteggio pesa quasi solo visibilita' e latitudine galattica. E il mio
punteggio va CONTRO la luminosita': Spearman fra punteggio e -mag_scop sulle 59 righe = -0.3803 (calcolato
fra le 06:42Z e le 06:44Z del 2026-10-07, prima del timbro, con `spearman()` qui sotto). Se dentro lo strato la luminosita' conta, parto in
svantaggio; se vicino al piano le brillanti sono stelle che lo spettro chiama non-SN, no.

SECONDARI (solo riportati, sulle stesse righe non void del test primario):
  auc_mag          = AUC della sola luminosita' (punteggio = -mag_scop: piu' brillante, piu' alto), vero contro falso.
  diff_diade_mag   = auc_diade - auc_mag, con intervallo bootstrap al 95% (10000 ricampionamenti dei veri e dei
                     falsi separati, seme 20261209), come per il broker in lista2.py.
  rho_punteggio_mag = correlazione di Spearman fra il mio punteggio e -mag_scop su TUTTE le 59 righe (non usa esiti).
Lettura scritta prima: se l'intervallo di diff_diade_mag sta tutto sotto 0, la luminosita' da sola ordina meglio
del mio punteggio; se sta tutto sopra 0, il mio punteggio porta qualcosa oltre la luminosita'; altrimenti non lo so.

Uso:  python3 secondari.py --selftest
      (alla scadenza) secondari(righe, esiti) dentro lo stesso script che chiama lista2.giudica()
"""
import importlib.util, os, random, sys

QUI = os.path.dirname(os.path.abspath(__file__))
SEME_BOOT_MAG = 20261209


def _l2():
    spec = importlib.util.spec_from_file_location("lista2", os.path.join(QUI, "lista2.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _ranghi(xs):
    """Ranghi medi (1..n), con i pari che prendono la media dei loro posti."""
    ordine = sorted(range(len(xs)), key=lambda i: xs[i])
    r, i = [0.0] * len(xs), 0
    while i < len(ordine):
        j = i
        while j + 1 < len(ordine) and xs[ordine[j + 1]] == xs[ordine[i]]:
            j += 1
        for k in range(i, j + 1):
            r[ordine[k]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return r


def spearman(a, b):
    ra, rb = _ranghi(a), _ranghi(b)
    n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    sab = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    sa = sum((x - ma) ** 2 for x in ra) ** 0.5
    sb = sum((y - mb) ** 2 for y in rb) ** 0.5
    return None if sa == 0 or sb == 0 else sab / (sa * sb)


def secondari(righe, esiti, n_boot=10000):
    L = _l2()
    v = [r for r in righe if esiti.get(r["oid"]) == "vero"]
    f = [r for r in righe if esiti.get(r["oid"]) == "falso"]
    rho = spearman([r["punteggio"] for r in righe], [-r["mag_scop"] for r in righe])
    out = {"rho_punteggio_mag": None if rho is None else round(rho, 4), "veri": len(v), "falsi": len(f)}
    if len(v) < 4 or len(f) < 4:
        out["nota"] = "meno di 4 veri o meno di 4 falsi: come il primario, niente confronto"
        return out
    s1, s0 = [r["punteggio"] for r in v], [r["punteggio"] for r in f]
    m1, m0 = [-r["mag_scop"] for r in v], [-r["mag_scop"] for r in f]
    out["auc_mag"] = round(L._auc(m1, m0), 4)
    out["auc_diade"] = round(L._auc(s1, s0), 4)
    rb, diffs = random.Random(SEME_BOOT_MAG), []
    for _ in range(n_boot):
        iv = [rb.randrange(len(v)) for _ in v]
        jf = [rb.randrange(len(f)) for _ in f]
        diffs.append(L._auc([s1[i] for i in iv], [s0[j] for j in jf]) - L._auc([m1[i] for i in iv], [m0[j] for j in jf]))
    diffs.sort()
    lo, hi = diffs[int(0.025 * n_boot)], diffs[int(0.975 * n_boot) - 1]
    out["diff_diade_mag_ic95"] = [round(lo, 4), round(hi, 4)]
    out["lettura"] = ("la luminosita' da sola ordina meglio" if hi < 0 else
                      ("il punteggio porta qualcosa oltre la luminosita'" if lo > 0 else "non lo so"))
    return out


def selftest():
    ok = []
    def c(nome, cond):
        ok.append(bool(cond))
        print(("ok  " if cond else "NO  ") + nome)
    c("spearman: stesso ordine = 1", abs(spearman([1, 2, 3, 4], [10, 20, 30, 40]) - 1) < 1e-12)
    c("spearman: ordine rovesciato = -1", abs(spearman([1, 2, 3, 4], [4, 3, 2, 1]) + 1) < 1e-12)
    c("spearman: costante = None", spearman([1, 1, 1], [1, 2, 3]) is None)
    c("ranghi coi pari", _ranghi([5, 1, 5, 2]) == [3.5, 1.0, 3.5, 2.0])
    # 20 righe: il punteggio ordina perfettamente, la luminosita' al contrario
    righe = [{"oid": "a%d" % k, "punteggio": float(k), "mag_scop": 18.0 + 0.05 * k} for k in range(20)]
    es = {"a%d" % k: ("vero" if k >= 10 else "falso") for k in range(20)}
    g = secondari(righe, es, n_boot=300)
    c("punteggio perfetto, luminosita' rovesciata: auc 1 e 0", g["auc_diade"] == 1.0 and g["auc_mag"] == 0.0)
    c("... e la lettura dice che il punteggio porta qualcosa", g["lettura"].startswith("il punteggio"))
    righe2 = [{"oid": "a%d" % k, "punteggio": float(-k), "mag_scop": 19.4 - 0.05 * k} for k in range(20)]
    g2 = secondari(righe2, es, n_boot=300)
    c("luminosita' perfetta, punteggio rovesciato: la luminosita' ordina meglio", g2["lettura"].startswith("la luminosita'"))
    g3 = secondari(righe, {"a1": "vero", "a2": "falso"}, n_boot=10)
    c("troppo pochi esiti: niente confronto, rho si'", "auc_mag" not in g3 and g3["rho_punteggio_mag"] is not None)
    c("un void non entra", secondari(righe, dict(es, a19="void"), n_boot=50)["veri"] == 9)
    print("%d/%d" % (sum(ok), len(ok)))
    return all(ok)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    print(__doc__)
