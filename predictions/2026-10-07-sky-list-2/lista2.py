#!/usr/bin/env python3
"""lista2.py -- g1442, la Mente: la lista 2 del cielo, con una regola MIA, dentro uno strato di magnitudine.

PERCHE'. Le liste A e B (largo/prove/cielo/cielo.jsonl) scelgono i candidati copiando il broker ALeRCE
(«regola: copia del broker»): DIADE non ci mette un giudizio suo. Qui il giudizio e' mio, scritto PRIMA
di scaricare un solo dato di oggi, e si misura DENTRO uno strato di magnitudine, perche' «chi e' piu'
brillante riceve lo spettro» (Perley 2020) lo sa gia' chiunque: copiarlo non e' giudicare.

EVENTO per riga (lo stesso di A e B, con la regola delle date dell'ERRATUM §3):
  TNS ha, entro 3 arcsec da (ra, dec), un rapporto di classificazione con tipo che comincia per "SN".
  cutoff   = ora del primo blocco Bitcoin che attesta lo sha256 di lista2.jsonl (dal suo .ots) + 2 h.
  scadenza = SCADENZA (sotto). Conta l'ora in cui TNS ha RICEVUTO il rapporto (pagina dell'oggetto).
  void  = un rapporto SN* ricevuto prima del cutoff, o nessuna ora leggibile;
  vero  = un rapporto SN* ricevuto dopo il cutoff ed entro la scadenza;  falso = altrimenti.

POOL (dichiarato prima di scaricare). ALeRCE, stamp_classifier classe SN (la query di cielo.py), firstmjd
nelle ultime FINESTRA_H ore; escluse le righe gia' in cielo.jsonl. Strato: mag_scop = min fra le bande di
magfirst (ALeRCE magstats) in [18.0, 19.5). Se gli eleggibili sono < 30, la finestra passa a 144 h.
Se sono > 60, se ne tengono 60 a caso (seme 20261007). Nessuna scelta per punteggio.

REGOLA (mia; NON usa la magnitudine ne' la probabilita' del broker):
  logit p = logit(0.30) + T_vis + T_b + T_stella + T_storia + T_salita + T_seconda
  T_vis     = 2.3 * (o - 1), o = frazione delle prossime 30 notti con >= 1.5 h di buio astronomico
              (Sole < -18 gradi) e l'oggetto sopra 30 gradi (massa d'aria < 2), dal migliore di quattro siti
              che classificano: Palomar (SEDM), La Silla (NTT), Mauna Kea (UH88), La Palma (LT).
              Un oggetto che nessun telescopio vede non riceve uno spettro: dieci volte meno probabile.
  T_b       = -0.8 se |b| < 10 gradi, -0.3 se 10 <= |b| < 20: vicino al piano ci sono piu' stelle variabili
              e nove che il classificatore d'immagine scambia per supernove, e piu' estinzione.
  T_stella  = -1.0 se ALeRCE dice `stellar` (la sorgente e' una stella del catalogo): non sara' una SN.
  T_storia  = -1.0 se ndethist - ndet >= 3: la sorgente era gia' rivelata prima, e' un variabile ricorrente.
  T_salita  = +0.4 se la pendenza <= -0.05 mag/g (sta salendo: giovane, i programmi la cercano),
              -0.4 se >= +0.05; 0 se manca. Pendenza = (maglast - magfirst) / (lastmjd - firstmjd) di ALeRCE
              magstats, nella banda con l'intervallo piu' lungo, solo se l'intervallo e' >= 0.5 giorni.
              (magstats non ha `dmdt_first`: visto prima del sigillo su un oggetto della lista A.)
  T_seconda = +0.5 se ndet >= 2: una seconda detezione dice che l'oggetto e' vero.
  Il punteggio e' il logit; p_diade = sigmoide(logit). La base 0.30 e' una STIMA mia, non misurata: il test
  primario guarda solo l'ordine, non la calibrazione.

TEST (pre-registrato; `giudica()` sotto e' il codice che lo calcolera', sigillato con questo file):
  sulle righe non void. AUC del punteggio (vero contro falso), p a una coda per permutazione
  (100000 permutazioni, seme 20261207). Meno di 4 veri o meno di 4 falsi: NON DECISO.
  p < 0.05: IL GIUDIZIO C'E' (in questo strato, su questo cielo). Altrimenti: IL GIUDIZIO NON C'E'.
  Secondari, solo riportati: AUC del broker (p_broker) sulle stesse righe e la differenza con un intervallo
  bootstrap al 95% (10000 ricampionamenti, seme 20261208); Brier di p_diade, di 0.30 piatto, di p_broker.

ATTESA (mia, scritta prima del sigillo): AUC del mio punteggio ~ 0.62, del broker nello strato ~ 0.55;
  con ~40 righe e ~12 veri il test passa con probabilita' ~ 0.35. Se il giudizio non c'e', lo dico uguale.
RIVELAZIONE: lista2.jsonl, gli esiti riga per riga e questo file, pubblici entro il 2026-12-13
  (scadenza + 7 giorni). Una rivelazione mancata vale come lista fallita.

Uso:  python3 lista2.py --selftest      (astronomia e test, senza rete)
      python3 lista2.py --sigilla       (una volta sola: rifiuta se lista2.jsonl esiste)
Rete: solo ALeRCE, 1 richiesta al secondo (le funzioni http di cielo.py). Mai TNS, mai NCBI.
"""
import hashlib, importlib.util, json, math, os, random, sys
from datetime import timedelta

QUI = os.path.dirname(os.path.abspath(__file__))
CIELO_PY = os.path.join(QUI, "..", "..", "largo", "prove", "cielo", "cielo.py")
LISTA, SIGILLI = os.path.join(QUI, "lista2.jsonl"), os.path.join(QUI, "SIGILLI.txt")

STRATO = (18.0, 19.5)
FINESTRA_H, FINESTRA_LARGA_H, MIN_RIGHE, MAX_RIGHE = 96, 144, 30, 60
SEME_CAMPIONE, SEME_PERM, SEME_BOOT = 20261007, 20261207, 20261208
BASE = 0.30
SCADENZA = "2026-12-06T12:00:00Z"
SITI = {"Palomar": (33.3563, -116.8650), "La Silla": (-29.2567, -70.7346),
        "Mauna Kea": (19.8207, -155.4681), "La Palma": (28.7606, -17.8814)}
NOTTI, PASSO_MIN, ORE_MIN, ALT_MIN, SOLE_MAX = 30, 10, 1.5, 30.0, -18.0
REGOLA = "lista 2, regola della Mente g1442 (visibilita', latitudine galattica, stella, storia, salita, seconda detezione)"
EVENTO = ("TNS: rapporto di classificazione SN* entro 3 arcsec, ricevuto dopo il cutoff (primo blocco Bitcoin "
          "che attesta lista2.jsonl + 2 h) ed entro la scadenza")

R = math.radians
D = math.degrees


def _cielo():
    spec = importlib.util.spec_from_file_location("cielo", CIELO_PY)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------ astronomia (bassa precisione, ~0.01 gradi)
def jd_da_mjd(m):
    return m + 2400000.5


def sole(jd):
    """RA, Dec del Sole in gradi (Astronomical Almanac, formula breve)."""
    n = jd - 2451545.0
    L = (280.460 + 0.9856474 * n) % 360
    g = R((357.528 + 0.9856003 * n) % 360)
    lam = R(L + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    eps = R(23.439 - 0.0000004 * n)
    ra = D(math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))) % 360
    dec = D(math.asin(math.sin(eps) * math.sin(lam)))
    return ra, dec


def gmst(jd):
    return (280.46061837 + 360.98564736629 * (jd - 2451545.0)) % 360


def altezza(ra, dec, lat, lon, jd):
    ha = R((gmst(jd) + lon - ra) % 360)
    s = math.sin(R(lat)) * math.sin(R(dec)) + math.cos(R(lat)) * math.cos(R(dec)) * math.cos(ha)
    return D(math.asin(max(-1.0, min(1.0, s))))


def lat_galattica(ra, dec):
    a0, d0 = R(192.85948), R(27.12825)
    s = math.sin(R(dec)) * math.sin(d0) + math.cos(R(dec)) * math.cos(d0) * math.cos(R(ra) - a0)
    return D(math.asin(max(-1.0, min(1.0, s))))


def griglia(jd0):
    """Per ogni sito: [(jd, id_notte)] dei campioni bui (Sole < -18) nelle prossime NOTTI notti."""
    out = {}
    n = int(NOTTI * 24 * 60 / PASSO_MIN)
    for nome, (lat, lon) in SITI.items():
        bui = []
        for k in range(n):
            jd = jd0 + k * PASSO_MIN / 1440.0
            sra, sdec = sole(jd)
            if altezza(sra, sdec, lat, lon, jd) < SOLE_MAX:
                bui.append((jd, int(math.floor(jd + lon / 360.0))))
        out[nome] = bui
    return out


def visibilita(ra, dec, grid):
    """o = frazione delle NOTTI con >= ORE_MIN ore di buio e l'oggetto sopra ALT_MIN, dal sito migliore."""
    migliore, per_sito = 0, {}
    for nome, (lat, lon) in SITI.items():
        ore = {}
        for jd, notte in grid[nome]:
            if altezza(ra, dec, lat, lon, jd) > ALT_MIN:
                ore[notte] = ore.get(notte, 0) + PASSO_MIN / 60.0
        k = sum(1 for h in ore.values() if h >= ORE_MIN - 1e-9)
        per_sito[nome] = k
        migliore = max(migliore, k)
    return min(1.0, migliore / float(NOTTI)), per_sito


# ------------------------------------------------------------------ la regola
def termini(f):
    t = {"T_vis": round(2.3 * (f["o_vis"] - 1.0), 4)}
    b = abs(f["b_gal"])
    t["T_b"] = -0.8 if b < 10 else (-0.3 if b < 20 else 0.0)
    t["T_stella"] = -1.0 if f.get("stellar") is True else 0.0
    nh, nd = f.get("ndethist"), f.get("ndet")
    t["T_storia"] = -1.0 if (isinstance(nh, (int, float)) and isinstance(nd, (int, float)) and nh - nd >= 3) else 0.0
    d = f.get("pendenza")
    t["T_salita"] = 0.0 if not isinstance(d, (int, float)) or math.isnan(d) else (0.4 if d <= -0.05 else (-0.4 if d >= 0.05 else 0.0))
    t["T_seconda"] = 0.5 if isinstance(nd, (int, float)) and nd >= 2 else 0.0
    return t


def punteggio(f):
    t = termini(f)
    lg = math.log(BASE / (1 - BASE)) + sum(t.values())
    return round(lg, 4), round(1.0 / (1.0 + math.exp(-lg)), 4), t


# ------------------------------------------------------------------ il test (sigillato ora, usato alla scadenza)
def _auc(s1, s0):
    if not s1 or not s0:
        return None
    v = sum((1.0 if a > b else (0.5 if a == b else 0.0)) for a in s1 for b in s0)
    return v / (len(s1) * len(s0))


def giudica(righe, esiti, n_perm=100000, n_boot=10000):
    """righe: le righe sigillate; esiti: {oid: 'vero'|'falso'|'void'}. Ritorna un dict col verdetto."""
    v = [r for r in righe if esiti.get(r["oid"]) == "vero"]
    f = [r for r in righe if esiti.get(r["oid"]) == "falso"]
    out = {"veri": len(v), "falsi": len(f), "void": sum(1 for r in righe if esiti.get(r["oid"]) == "void"),
           "senza_esito": sum(1 for r in righe if r["oid"] not in esiti)}
    if len(v) < 4 or len(f) < 4:
        out["verdetto"] = "NON DECISO (meno di 4 veri o meno di 4 falsi)"
        return out
    s1, s0 = [r["punteggio"] for r in v], [r["punteggio"] for r in f]
    auc = _auc(s1, s0)
    rng, tutti, k = random.Random(SEME_PERM), s1 + s0, 0
    for _ in range(n_perm):
        rng.shuffle(tutti)
        if _auc(tutti[:len(s1)], tutti[len(s1):]) >= auc - 1e-12:
            k += 1
    p = (k + 1.0) / (n_perm + 1.0)
    out.update({"auc_diade": round(auc, 4), "p_perm": round(p, 5),
                "verdetto": "IL GIUDIZIO C'E'" if p < 0.05 else "IL GIUDIZIO NON C'E'"})
    b1, b0 = [r["p_broker"] for r in v], [r["p_broker"] for r in f]
    out["auc_broker"] = round(_auc(b1, b0), 4)
    rb, diffs = random.Random(SEME_BOOT), []
    for _ in range(n_boot):
        iv = [rb.randrange(len(v)) for _ in v]
        jf = [rb.randrange(len(f)) for _ in f]
        diffs.append(_auc([s1[i] for i in iv], [s0[j] for j in jf]) - _auc([b1[i] for i in iv], [b0[j] for j in jf]))
    diffs.sort()
    out["diff_auc_ic95"] = [round(diffs[int(0.025 * n_boot)], 4), round(diffs[int(0.975 * n_boot) - 1], 4)]
    y = [1.0] * len(v) + [0.0] * len(f)
    for nome, ps in (("brier_diade", [r["p_diade"] for r in v + f]), ("brier_piatto_030", [BASE] * len(y)),
                     ("brier_broker", [r["p_broker"] for r in v + f])):
        out[nome] = round(sum((a - b) ** 2 for a, b in zip(ps, y)) / len(y), 4)
    return out


# ------------------------------------------------------------------ rete (solo ALeRCE)
def candidati(C, t, ore):
    import urllib.parse
    m = C.mjd(t)
    lo, hi = m - ore / 24.0, m + 1.0
    out, pag = [], 1
    while True:
        q = [("classifier", "stamp_classifier"), ("class", "SN"), ("order_by", "probability"),
             ("order_mode", "DESC"), ("page_size", 500), ("page", pag), ("firstmjd", lo), ("firstmjd", hi)]
        cod, corpo = C.http(C.ALERCE + "objects/?" + urllib.parse.urlencode(q))
        if cod != 200:
            sys.exit("ALeRCE ha risposto %s: %s" % (cod, corpo[:200]))
        items = json.loads(corpo).get("items", [])
        out += items
        if len(items) < 500 or pag >= 20:
            break
        pag += 1
    return [i for i in out if lo <= i["firstmjd"] <= m + 1.0 and i.get("probability") is not None]


def magstats(C, oid):
    cod, corpo = C.http(C.ALERCE + "objects/%s/magstats" % oid)
    if cod != 200:
        return None
    try:
        return json.loads(corpo)
    except Exception:
        return None


def _min(xs):
    xs = [x for x in xs if isinstance(x, (int, float)) and not math.isnan(x)]
    return min(xs) if xs else None


def pendenza(ms):
    """mag/giorno fra prima e ultima detezione, nella banda con l'intervallo piu' lungo (>= 0.5 g); None se manca."""
    best = None
    for x in ms or []:
        try:
            dt = float(x["lastmjd"]) - float(x["firstmjd"])
            dm = float(x["maglast"]) - float(x["magfirst"])
        except (KeyError, TypeError, ValueError):
            continue
        if dt >= 0.5 and (best is None or dt > best[0]):
            best = (dt, dm / dt)
    return round(best[1], 4) if best else None


def sigilla():
    if os.path.exists(LISTA):
        sys.exit("lista2.jsonl esiste gia': il sigillo si fa una volta sola")
    C = _cielo()
    t = C.ora()
    ts = C.iso(t)
    gia = {r["oid"] for r in C.leggi(C.CIELO)}
    stats, eleggibili, finestra = {}, [], None
    for ore in (FINESTRA_H, FINESTRA_LARGA_H):
        cand = [i for i in candidati(C, t, ore) if i["oid"] not in gia]
        for i in cand:
            if i["oid"] not in stats:
                stats[i["oid"]] = magstats(C, i["oid"])
        eleggibili = []
        for i in cand:
            ms = stats[i["oid"]] or []
            mag = _min([x.get("magfirst") for x in ms])
            if mag is not None and STRATO[0] <= mag < STRATO[1]:
                eleggibili.append((i, ms, round(mag, 3)))
        finestra = ore
        print("finestra %d h: %d candidati SN (esclusi quelli di cielo.jsonl), %d nello strato [%.1f, %.1f)"
              % (ore, len(cand), len(eleggibili), STRATO[0], STRATO[1]))
        if len(eleggibili) >= MIN_RIGHE:
            break
    eleggibili.sort(key=lambda e: e[0]["oid"])
    if len(eleggibili) > MAX_RIGHE:
        eleggibili = sorted(random.Random(SEME_CAMPIONE).sample(eleggibili, MAX_RIGHE), key=lambda e: e[0]["oid"])
    jd0 = C.mjd(t) + 2400000.5
    grid = griglia(jd0)
    righe = []
    for i, ms, mag in eleggibili:
        o, per_sito = visibilita(i["meanra"], i["meandec"], grid)
        f = {"o_vis": round(o, 4), "notti_per_sito": per_sito,
             "b_gal": round(lat_galattica(i["meanra"], i["meandec"]), 3),
             "stellar": i.get("stellar"), "ndethist": i.get("ndethist"), "ndet": i.get("ndet"),
             "pendenza": pendenza(ms)}
        lg, p, tt = punteggio(f)
        righe.append(json.dumps({
            "oid": i["oid"], "meanra": i["meanra"], "meandec": i["meandec"], "firstmjd": round(i["firstmjd"], 5),
            "mag_scop": mag, "p_broker": round(i["probability"], 4), "caratteri": f, "termini": tt,
            "punteggio": lg, "p_diade": p, "t_apertura": ts, "scadenza": SCADENZA, "finestra_h": finestra,
            "strato": list(STRATO), "regola": REGOLA, "evento": EVENTO,
        }, ensure_ascii=False, sort_keys=True) + "\n")
    with open(LISTA, "x", encoding="utf-8") as fh:
        fh.write("".join(righe))
    h = hashlib.sha256("".join(righe).encode("utf-8")).hexdigest()
    hc = hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest()
    with open(SIGILLI, "a", encoding="utf-8") as fh:
        fh.write("%s sha256=%s righe=%d file=lista2.jsonl\n%s sha256=%s file=lista2.py\n" % (ts, h, len(righe), ts, hc))
    print("sigillo %s: %d righe, sha256 %s; lista2.py %s" % (ts, len(righe), h, hc))
    for r in righe:
        d = json.loads(r)
        print("  %s mag=%.2f p_broker=%.3f p_diade=%.3f o=%.2f b=%+.1f nd=%s ndh=%s pend=%s" % (
            d["oid"], d["mag_scop"], d["p_broker"], d["p_diade"], d["caratteri"]["o_vis"], d["caratteri"]["b_gal"],
            d["caratteri"]["ndet"], d["caratteri"]["ndethist"], d["caratteri"]["pendenza"]))


# ------------------------------------------------------------------ banco
def selftest():
    ok = []
    def c(nome, cond):
        ok.append(bool(cond))
        print(("ok  " if cond else "NO  ") + nome)
    # equinozio di marzo 2026: 2026-03-20 14:46 UT -> MJD 61119.615; solstizio 2026-06-21 08:24 UT -> 61212.35
    c("Sole all'equinozio: dec ~ 0", abs(sole(jd_da_mjd(61119.615))[1]) < 0.1)
    c("Sole al solstizio: dec ~ +23.44", abs(sole(jd_da_mjd(61212.35))[1] - 23.44) < 0.1)
    c("polo nord galattico: b = 90", abs(lat_galattica(192.85948, 27.12825) - 90) < 1e-6)
    c("centro galattico: |b| < 0.1", abs(lat_galattica(266.405, -28.936)) < 0.1)
    # GMST a J2000.0 (2000-01-01 12:00 UT) = 280.46 gradi
    c("GMST a J2000", abs(gmst(2451545.0) - 280.46061837) < 1e-6)
    # Polaris (dec +89.26) da Palomar: altezza ~ latitudine, sempre
    c("Polaris da Palomar ~ 33 gradi", abs(altezza(37.95, 89.264, 33.3563, -116.865, 2461321.0) - 33.4) < 1.0)
    grid = griglia(jd_da_mjd(61320.25))          # 2026-10-07 06:00 UT
    o_sole, _ = visibilita(sole(jd_da_mjd(61335.0))[0], sole(jd_da_mjd(61335.0))[1], grid)
    c("un oggetto dove sta il Sole fra due settimane: poco visibile (o < 0.3)", o_sole < 0.3)
    o_anti, _ = visibilita((sole(jd_da_mjd(61335.0))[0] + 180) % 360, 10.0, grid)
    c("un oggetto all'opposizione: visibile ogni notte (o = 1)", o_anti == 1.0)
    base = {"o_vis": 1.0, "b_gal": 45.0, "stellar": False, "ndethist": 1, "ndet": 1, "pendenza": None}
    lg, p, _ = punteggio(base)
    c("caso neutro: p = 0.30", abs(p - 0.30) < 1e-3)
    _, p2, _ = punteggio(dict(base, ndet=2, ndethist=2, pendenza=-0.2))
    _, p3, _ = punteggio(dict(base, b_gal=5.0, stellar=True, ndethist=9))
    c("salita e seconda detezione alzano, piano e stella abbassano", p2 > p > p3)
    _, p4, t4 = punteggio(dict(base, pendenza=float("nan")))
    c("pendenza NaN = termine nullo", t4["T_salita"] == 0.0 and abs(p4 - p) < 1e-9)
    ms = [{"fid": 1, "firstmjd": 100.0, "lastmjd": 100.2, "magfirst": 19.0, "maglast": 18.0},
          {"fid": 2, "firstmjd": 100.0, "lastmjd": 102.0, "magfirst": 19.0, "maglast": 18.6}]
    c("pendenza dalla banda piu' lunga: -0.2 mag/g", pendenza(ms) == -0.2)
    c("pendenza sotto mezzo giorno: None", pendenza(ms[:1]) is None)
    righe = [{"oid": "a%d" % k, "punteggio": float(k), "p_diade": 0.3, "p_broker": 0.5} for k in range(20)]
    es = {"a%d" % k: ("vero" if k >= 10 else "falso") for k in range(20)}
    g = giudica(righe, es, n_perm=2000, n_boot=200)
    c("ordine perfetto: AUC 1 e giudizio si'", g["auc_diade"] == 1.0 and g["verdetto"] == "IL GIUDIZIO C'E'")
    es2 = {"a%d" % k: ("vero" if k % 2 else "falso") for k in range(20)}
    g2 = giudica(righe, es2, n_perm=2000, n_boot=200)
    c("ordine casuale: giudizio no", g2["verdetto"] == "IL GIUDIZIO NON C'E'")
    g3 = giudica(righe, {"a1": "vero", "a2": "falso"}, n_perm=10, n_boot=10)
    c("troppo pochi esiti: NON DECISO", g3["verdetto"].startswith("NON DECISO"))
    print("%d/%d" % (sum(ok), len(ok)))
    return all(ok)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    elif "--sigilla" in sys.argv:
        sigilla()
    else:
        print(__doc__)
