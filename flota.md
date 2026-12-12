# Flota allensteinrouter — praca nad allensteincomputing

Flota zbudowana z modeli, które odpowiedziały w pingu (2026-12-13, 121 model z omp).
Czas = odpowiedź na „Reply with exactly: ok" przez router lokalny (ms, 1 pomiar).
Pełne wyniki: `ping-report.md`, `ping-results.json`. Lista: `lista-modeli.md`.

## Role

### scout — szybki przeszukiwacz (skany, klasyfikacja, kontrola formatu)

| Selektor omp | Czas |
|---|---|
| `allensteinrouter/or/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` | 10372 |
| `allensteinrouter/or/nvidia/nemotron-3.5-lightning:free` | 11200 |
| `allensteinrouter/kilo/stealth/glyph-cluster` | 11643 |
| `allensteinrouter/kilo/reflection/beam-contributor` | 12957 |
| `allensteinrouter/or/liquid/lfm-3-1.7b:free` | 13412 |

### worker — kod i dokumentacja w 1 pliku

| Selektor omp | Czas |
|---|---|
| `allensteinrouter/or/~recursive/flint-latest:free` | 11453 |
| `allensteinrouter/or/recursive/flint-v1.1:free` | 11890 |
| `allensteinrouter/or/nvidia/nemotron-3.5-super-vl:free` | 15970 |
| `allensteinrouter/kilo/nvidia/nemotron-3.5-super-vl:free` | 16720 |
| `allensteinrouter/orca/tencent/hy4-preview-free` | 16997 |
| `allensteinrouter/kilo/nvidia/nemotron-3.5-lightning:free` | 19654 |
| `allensteinrouter/or/scaledown/toolcall:free` | wymaga tools (omp wysyła) |

### deep — dowód, debug, review (wolne i mocne)

| Selektor omp | Czas |
|---|---|
| `allensteinrouter/or/nvidia/nemotron-3-ultra-550b-a55b:free` | 24454 |
| `allensteinrouter/or/meta/muse-ember-1.1:free` | 26955 |
| `allensteinrouter/kilo/recursive/flint-v1.1:free` | 39110 |

### fallback — router losujący z puli free

| Selektor omp | Czas |
|---|---|
| `allensteinrouter/or/openrouter/free` | 10592 |
| `allensteinrouter/kilo/openrouter/free` | 32644 |

Kolejność: pierwszy wolny w roli, przy błędzie następny z listy, na końcu fallback.

## Rezerwa (LIMIT — ponowić po przerwie, wolny tor obciążony)

- `or/google/gemma-4-26b-a4b-it:free`, `or/google/gemma-4-31b-it:free` — błąd providera upstream.
- OrcaRouter free lane (8): `orca/free`, `fusion`, `fusion-flash`, `fusion-mini`,
  `deepseek-v4-flash-free`, `v4.1-flash-free`, `z-ai/glm-5.3-flash-free`, `tencent/hy3-free`
  (pełne selektory: `allensteinrouter/` + id z routerów).

## Rozszerzenie po darmowym kluczu (87 modeli uno/)

Wszystkie `uno/*` z omp wymagają darmowego klucza UnoRouter do czatu.
Po utworzeniu klucza: ustaw `UNOROUTER_API_KEY` w środowisku procesu routera
i zrestartuj (`o2ctl services restart allensteinrouter`). Wtedy uno/ wchodzi
do puli scout/worker wg ponownego pingu:
`python3 /home/ms/tmp/allensteinrouter/ping_models.py`.

## Użycie

```bash
omp -p --model allensteinrouter/or/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free "zadanie"
omp -p --model allensteinrouter/or/nvidia/nemotron-3-ultra-550b-a55b:free "zadanie trudne"
```

Subagent w sesji: lider ustawia model subagenta wpisem pod adres agent z identyfikatorem sesji i sciezka /model; wartoscia jest pelny selektor omp (przyklad: allensteinrouter/or/openrouter/free).

## Kolejnosc awaryjna

Ping 2026-12-13: OK=16, LIMIT=10, KLUCZ=89 (uno 87 + r9 2), BLAD=1, TIMEOUT=5.
Przy bledzie modelu: nastepny z tej samej roli, potem fallback roli, potem fallback ogolny.
LIMIT i TIMEOUT ponawiac po przerwie (wolny tor / wolna bramka Kilo).