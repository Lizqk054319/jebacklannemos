# Kosa AutoMarket — zapis rozmowy i handoff
Data: 29.12.2026

## Polecenie użytkownika
„Dobra to rób to wszystko i teraz postaraj się zrobić wszystko nie tylko najważniejsze rzeczy tylko wszystko gui itp a i zrób zapis chatu”.

Zachować wcześniejsze wymagania:
- Pracować bezpośrednio w repozytorium `Lizqk054319/jebacklannemos`.
- Nie wysyłać pośrednich/testowych EXE. Tylko kompletny, przetestowany finalny Windows EXE z linkiem do konkretnego GitHub Actions artifact/run.
- Nie oznaczać funkcji jako gotowej bez testów i walidacji.
- Wszystkie interakcje z Robloxem wyłącznie przez zwykłe, widoczne UI; bez memory inspection, injection, ukrytych RemoteEvents ani bypassów.
- Użytkownik chce całościowego dopracowania aplikacji, w tym GUI, a nie tylko krytycznych modułów.
- Ten plik jest zapisem tej sesji i punktem wznowienia.

## PR #6 — zamknięty
PR #6 „Require stable two-frame inventory verification” został scalony do main.
- Head przed merge: `d45c0d6abed93ebcc0ac68d53ba96051e5e7ff29`.
- Merge commit: `1268fc1211b2d8e76d48b95d75ea2c171073f161`.
- Windows Build PR run `52539712115`: completed / success; build, testy, PyInstaller, START-HERE i upload artifact przeszły.
- Artifact kontrolny `KosaAutoMarket-Windows`, ID `18151623088`, 369,026,257 bajtów. To nie jest finalny build — nie udostępniać jako gotowego programu.
- Stabilna weryfikacja inventory wymaga dwóch klatek, identycznych wymiarów, wykrycia ekwipunku w obu i zgodnych tokenów OCR. Nadal jest tylko diagnostyczna/read-only.

## GUI — rozpoczęty redesign
Branch: `feature/gui-command-center-redesign`.
- Commit `782f6dd75dd276baed312526f2442f04548c7f25`: przebudowa głównego GUI.
- Zmiana w `main.py`: nowy ciemny fioletowy styl, lewa nawigacja, nagłówek CONTROL CENTER, panel hero z START SCAN / STOP / PODGLĄD EKRANU, cztery KPI (wykryte oferty, aktywne filtry, zapisane zakupy, grupy cen), podgląd pulpitu i LIVE ACTIVITY; KPI odświeżają się z danymi.
- Commit `4d7c61672f9f3b4a97c6ef0f90d6776f47b2027f`: README opisuje nowy układ i START SCAN.
- To pierwszy etap redesignu, nie pełne zakończenie GUI. Należy sprawdzić Python Checks/Windows Build dla branch, naprawić ewentualne błędy i dopracować: Item Registry, oddzielną listę BUYING/SELLING, edycję/duplikowanie/usuwanie reguł, tabelę ofert i historię, ustawienia Refresh Rate / Confirm Delay / Restart Delay / Action Delay, overlay, walidację pól, responsywność i spójność widoków.
- Nie dodawać atrap kontrolek bez działania; zachować zgodność ze starym settings.json.

## Stan funkcji / granice
W repo istnieją moduły skanowania, OCR, parsera tooltipów, filtrów, mediany cen, detekcji siatki 9×4, kart bez hovera, nawigacji stron, rozpoznawania dialogu zakupu (read-only) i stabilnej diagnostyki ekwipunku. Brak realnych screenshotów Roblox do walidacji.

Nieukończone:
- wiarygodna detekcja rynku/siatki na rzeczywistym UI;
- walidacja kart, kolorów nazw, tooltipów i przycisków na rzeczywistym UI;
- automatyczny zakup;
- post-purchase inventory verification zintegrowane z transakcją;
- bezpieczny powrót do rynku przez NPC;
- automatyczne dane konta/overlay (nick i saldo pozostają ręczne);
- pełny finalny redesign UI.

Automatyczny zakup ma pozostać wyłączony, dopóki dialog nie jest stabilnie rozpoznany w dwóch klatkach, z pewnością OCR co najmniej 0.85, zieloną kontrolką po lewej i czerwoną „Wróć” po prawej. Brak pewności = brak kliknięcia. Bez realnych screenshotów nie zgadywać współrzędnych NPC, przycisków ani slotów.

## Następna kolejność
1. Sprawdzić CI dla `feature/gui-command-center-redesign`.
2. Naprawić GUI/kompilację/testy, potem PR.
3. Dopracować wszystkie widoki GUI i funkcjonalne ustawienia, nie tylko dashboard.
4. Rozszerzyć testy parserów, filtrów, KPI, ustawień i workflow skanera.
5. Przygotować walidację na prawdziwych screenach; raport diagnostyczny może zawierać prywatne informacje, więc przed udostępnieniem trzeba go przejrzeć.
6. Zintegrować zakup dopiero po potwierdzeniu bezpiecznego, widocznego przepływu i post-purchase check.
7. Dopiero po ukończeniu zakresu uruchomić finalny Windows build i przekazać artifact.

## Ciągłość pracy
Nie ma procesu pracującego samodzielnie po zakończeniu tury. Kontynuacja wymaga aktywnej rozmowy i narzędzi; nie obiecywać pracy w tle.
