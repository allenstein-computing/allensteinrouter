#!/usr/bin/env python3
"""Pinguje wszystkie modele allensteinrouter z omp przez lokalny router.

Zrodlo listy: `omp models allensteinrouter --json`.
Wyjscia: lista-modeli.md, ping-results.json, ping-report.md (katalog skryptu).
"""
import concurrent.futures
import json
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROUTER = "http://127.0.0.1:4010/v1/chat/completions"
TIMEOUT = 45
WORKERS = 6


def omp_models():
    raw = subprocess.run(["omp", "models", "allensteinrouter", "--json"],
                         capture_output=True, text=True, timeout=120).stdout
    return json.loads(raw)["models"]


def router_models():
    with urllib.request.urlopen("http://127.0.0.1:4010/v1/models", timeout=30) as r:
        return [m["id"] for m in json.loads(r.read())["data"]]


def classify(status, body):
    if status == 200 and body.get("choices"):
        return "OK", (body["choices"][0].get("message", {}).get("content") or "")[:40]
    msg = str((body.get("error") or {}).get("message", body))[:160]
    low = msg.lower()
    if status in (401, 403) or "api key" in low or "unauthor" in low:
        return "KLUCZ", msg
    if status == 429 or "capacity" in low or "rate" in low or "limit" in low:
        return "LIMIT", msg
    return "BLAD", msg


def ping(mid):
    t0 = time.time()
    req = urllib.request.Request(
        ROUTER,
        data=json.dumps({"model": mid,
                         "messages": [{"role": "user", "content": "Reply with exactly: ok"}],
                         "max_tokens": 64}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            status, body = r.status, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        status = e.code
        try:
            body = json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            body = {"error": {"message": "unparsable"}}
    except Exception as e:
        return {"model": mid, "status": "TIMEOUT", "ms": int((time.time() - t0) * 1000),
                "detail": f"{type(e).__name__}: {e}"[:120]}
    st, detail = classify(status, body)
    return {"model": mid, "status": st, "ms": int((time.time() - t0) * 1000), "detail": detail}


def main():
    models = omp_models()
    selectors = [m["selector"] for m in models]
    rids = [s.split("/", 1)[1] for s in selectors]
    all_router = router_models()

    lista = ["# Lista modeli allensteinrouter (omp) — stan na dzień pingowania", "",
             f"Provider omp: {len(rids)} modeli. Router /v1/models: {len(all_router)} modeli.", "",
             "## W omp (allensteinrouter/)", ""]
    cur = None
    for sel, rid in zip(selectors, rids):
        pref = rid.split("/", 1)[0]
        if pref != cur:
            lista += [f"### {pref}/", ""]
            cur = pref
        lista.append(f"- `{sel}`")
    lista += ["", f"## Tylko w routerze (bez wpisu w omp): {len(all_router) - len(rids)}", ""]
    cur = None
    for rid in sorted(set(all_router) - set(rids)):
        pref = rid.split("/", 1)[0]
        if pref != cur:
            lista += [f"### {pref}/", ""]
            cur = pref
        lista.append(f"- `{rid}`")
    (OUT / "lista-modeli.md").write_text("\n".join(lista) + "\n")

    print(f"pinguje {len(rids)} modeli, workers={WORKERS}...")
    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        results = list(ex.map(ping, rids))
    results.sort(key=lambda r: (r["status"] != "OK", r["ms"]))
    (OUT / "ping-results.json").write_text(json.dumps(results, indent=1, ensure_ascii=False))

    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    lines = ["# Raport pingu modeli allensteinrouter", "",
             f"Modeli: {len(results)}. Suma: " +
             ", ".join(f"{k}={v}" for k, v in sorted(counts.items())) +
             f". Czas pingu: {int(time.time() - t0)} s.", "",
             "| Model | Status | Czas [ms] | Szczegół |", "|---|---|---|---|"]
    for r in results:
        lines.append(f"| `{r['model']}` | {r['status']} | {r['ms']} | {r['detail'][:80]} |")
    (OUT / "ping-report.md").write_text("\n".join(lines) + "\n")
    print("podsumowanie:", counts)
    print("OK modele wg czasu:")
    for r in results:
        if r["status"] == "OK":
            print(f"  {r['ms']:6d} ms  {r['model']}")


if __name__ == "__main__":
    main()
