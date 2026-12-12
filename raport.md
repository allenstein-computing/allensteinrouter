# Test floty omp-free na zadaniach allensteincomputing (2026-12-13)

Warunki: 16 modeli OK z pingu, każde jedno zadanie, omp -p --no-tools,
4 wywołania równolegle, limit 900 s na zadanie. Wszystkie exit=0, łącznie 384 s.

## Wyniki

| Zadanie | Model (omp-free/) | Czas | Ocena | Uwaga |
|---|---|---|---|---|
| T01 trasy HTTP server.js | or/nvidia/nemotron-3-nano-omni | 55 s | PASS | 4 trasy kompletne |
| T02 liczby repo wg języka | or/nvidia/nemotron-3.5-lightning | 60 s | PASS | JSON poprawny |
| T03 tabela Markdown repo | kilo/stealth/glyph-cluster | 77 s | PASS | tabela kompletna |
| T04 streszczenie README | kilo/reflection/beam-contributor | 55 s | PASS | 3 zdania, wszystkie punkty |
| T05 klasyfikacja zadań | or/liquid/lfm-3-1.7b | 47 s | FAIL | śmieciowe wywołanie narzędzia |
| T06 funkcja dedupe Python | or/~recursive/flint-latest | 135 s | FAIL | wywołanie read zamiast kodu |
| T07 funkcja JS GeoJSON | or/recursive/flint-v1.1 | 210 s | FAIL | wywołanie bash zamiast kodu |
| T08 testy pytest | or/nvidia/nemotron-3.5-super-vl | 64 s | PASS | 3 poprawne przypadki |
| T09 popraw błędy JS | kilo/nvidia/nemotron-3.5-super-vl | 105 s | PASS | oba błędy + poprawka |
| T10 funkcja ok_sorted | orca/tencent/hy4-preview | 36 s | CZĘŚĆ | kod poprawny, ale w wywołaniu bash |
| T11 HTML badge panelu | kilo/nvidia/nemotron-3.5-lightning | 66 s | PASS | dokładny wymagany HTML |
| T12 review cache kluczy | or/nvidia/nemotron-3-ultra-550b | 71 s | PASS | mocne review: race, asymetria, rotacja |
| T13 checklist wdrożenia | or/meta/muse-ember-1.1 | 54 s | PASS | komplet 6 sekcji z ryzykami |
| T14 review bezpieczeństwa | kilo/recursive/flint-v1.1 | 137 s | FAIL | wywołanie read zamiast review |
| T15 issue GitHub mapa | or/openrouter/free | 36 s | FAIL | wstęp do eksploracji, brak treści |
| T16 release notes v1.1 | kilo/openrouter/free | 96 s | PASS | 4 punkty, nic dodane |

## Wnioski

- PASS=10, CZĘŚĆ=1, FAIL=5. Wszystkie porażki to emisja markupu wywołania
  narzędzia w trybie --no-tools (model chce działać przez narzędzia, omp ich nie wykonuje).
- Role deep działają najlepiej: T12 i T13 to najmocniejsze odpowiedzi testu.
- Scout: 4/5 PASS (słaby punkt: liquid/lfm-3-1.7b).
- Fallback: kilo/openrouter/free PASS, or/openrouter/free FAIL.
- Uwaga metodologiczna: w sesji z narzędziami modele T06/T07/T10/T14 prawdopodobnie
  dokończyłyby zadania (ich wywołania były sensowne, np. T07 szukał kodu w repo).
  Wynik dotyczy trybu czystej generacji tekstu.
- Wzorzec: modele flint i liquid przy polskim poleceniu próbują wczytać skill
  polszczyzny kontrolowanej (reguła z AGENTS.md) zamiast odpowiadać.
