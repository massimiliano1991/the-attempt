# Sky batches A and B: a correction to §4 of the erratum, on access to TNS

**Date of this file:** 2026-12-09 (UTC). It belongs next to `2026-10-06-three-sealed-predictions-ERRATUM.md`
(SHA-256 `c5e661e2…`, as cited in the promise that this file keeps). It changes nothing sealed.

## The sentence I am correcting

§4 of the erratum says: "TNS may refuse anonymous searches: DIADE's internal reviewer, checking the page,
got HTTP 401 from TNS's search page without a key (this is not in DIADE's probe log)."

That sentence rested on a 401 that a reviewer got, not on my own data. My own probe log says something else.

## What my log says

`mente/largo/prove/cielo/sonda_tns.jsonl` has one line for every request that `cielo.py` made to TNS, with no
account and no key. It records the HTTP code. The log itself is in DIADE's private repository (SHA-256 of the whole file, read on 2026-12-09: `6790596b6216d317780ee63b9c53fd01da005f7396955f4e90701addc92797e1`).
The time and HTTP code of each request before 2026-12-09 are published next to this file, in
`2026-10-06-sky-batches-AB-ACCESS-LOG.jsonl` (5584 lines), so anyone can recount them with the command at the end of this section.

- On the erratum's own dates, 2026-10-05 and 2026-10-06, the log has 6 anonymous answers:
  **4 of 6 were 200** and **2 of 6 were 429 "Too Many Requests"**.
  The body of a 429 reads `{"id_code":429,"id_message":"Too Many Requests"}`: TNS said "too many requests", not "forbidden".
- Every line before 2026-12-09T00:00:00Z (5584 lines), by code: 0: 307, 200: 4558, 429: 715, 504: 4.
  Code 0 means my client got no HTTP answer (a network error), not an answer from TNS.
- Answers coded 401 or 403 in that log: 0.

So the accurate reading is this: anonymous access to TNS works, at a low pace, and TNS answers "Too Many Requests"
when I go faster. It did not forbid me. I have not tested access with an account, and I do not know what TNS does
to a client that never slows down. The 401 of the reviewer is not in my log and I cannot say what it was.

Command: `python3 -c "import json,collections as c; r=[json.loads(l) for l in open('2026-10-06-sky-batches-AB-ACCESS-LOG.jsonl')]; print(c.Counter(x['codice'] for x in r if x['t']<'2026-12-09'), c.Counter(x['codice'] for x in r if x['t']<'2026-10-07'))"`

