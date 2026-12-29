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
- Commit `782f6dd75dd276baed312526f2442f04548c7f25`: pierwszy etap redesignu dashboardu.
- Commit `de360f44f0551657aeccc7e37dfc13e90085a829`: rozbudowa Item Registry i timing controls.
- Commit `d58c3c9dd632c3a607cf415de3c95af965839aad`: inicjalizacja stanu edycji reguły.
- Commit `6e6b00515caaf467a19cd57019b8c672f89d7754`: aktualizacja README.
- `main.py`: nowy ciemny fioletowy styl, lewa nawigacja, nagłówek CONTROL CENTER, panel hero z START SCAN / STOP / PODGLĄD EKRANU, cztery KPI (wykryte oferty, aktywne filtry, zapisane zakupy, grupy cen), podgląd pulpitu i LIVE ACTIVITY. KPI odświeżają się z danymi.
- Item Registry ma teraz dodawanie, edycję, duplikowanie, usuwanie i włączanie/wyłączanie reguł; zachowuje istniejący format konfiguracji.
- Settings ma funkcjonalne suwaki Refresh Rate, Action Delay i Restart Delay połączone z istniejącymi parametrami skanera. Confirm Delay jest jawnie zablokowany, bo automatyczny zakup pozostaje wyłączony.
- To nadal etapowy redesign, nie pełne zakończenie GUI. Należy sprawdzić Python Checks/Windows Build dla branch, naprawić ewentualne błędy i dopracować tabele, UX historii, overlay, walidację pól, responsywność i spójność widoków; nie dodawać atrap BUYING/SELLING bez rzeczywistej logiki.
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

## Dodatkowy zapis prac — 29.12.2026 (workflow UX)
Po scaleniu PR #7 rozpoczęto branch `feature/market-workflow-ux-hardening`.
- Historia ofert: dodano wyszukiwarkę działającą na historii i grupach cen, eksport pełnej historii do CSV (UTF-8 BOM, poprawne kolumny), potwierdzane czyszczenie historii oraz kolumnę najstarszej próbki obok najnowszej.
- Rejestr zakupów: wyraźnie oznaczono go jako ręczny, dodano usuwanie zaznaczonego wpisu i potwierdzane czyszczenie rejestru.
- Overlay: można go przeciągać; pozycja jest zapisywana w settings i przywracana po ponownym uruchomieniu. Usunięto wymuszanie pozycji przy każdym pokazaniu panelu.
- Item Registry: dodano wyszukiwarkę, edycję po dwukliku i czyszczenie/anulowanie formularza. Naprawiono duplikowanie reguły — kopia zachowuje rzeczywistą nazwę przedmiotu zamiast dodawać sufiks, który uniemożliwiałby dopasowanie.
- To zmiany źródłowe w trakcie walidacji. Nie są jeszcze scalone ani wydane; nie udostępniać buildów tej gałęzi jako finalnego EXE.

### Dodatkowe testy i poprawki techniczne — 29.12.2026
- Dodano `market_history.py`: testowalne funkcje wyszukiwania historii i eksportu CSV.
- Dodano `tests/test_market_history.py`: testy pustego zapytania, wyszukiwania bez rozróżniania wielkości liter, ignorowania None, eksportu polskich znaków i enchantów oraz starych rekordów bez enchantów.
- Workflow Python Checks i Windows Build kompiluje teraz `market_history.py`; Windows PyInstaller otrzymał jawny hidden-import tego modułu.
- Zaktualizowano quick-start Windows Build do aktualnego przycisku START SCAN / Overview.
- Weryfikacja PR #8 trwa; nie scalać przed sukcesem obu workflow.

### Backup ustawień i prywatność — 29.12.2026
- Dodano `market_config.py` z wersjonowanym formatem kopii ustawień oraz walidacją reguł i zakresów opóźnień.
- Dodano `tests/test_market_config.py`: round-trip backupu, wykluczenie danych konta/zgody/współrzędnych monitora, nieobsługiwanej wersji, pustych nazw, nieprawidłowego zakresu napraw i wartości NaN/poza zakresem.
- GUI Settings: eksport/import JSON z potwierdzeniem zastąpienia filtrów. Backup celowo nie eksportuje nicku, salda, zgody na przechwytywanie ekranu, ścieżki Tesseract ani współrzędnych siatki monitora.
- GUI Settings: przycisk cofnięcia zapisanej zgody na przechwytywanie pulpitu oraz resetu kalibracji rynku.
- Oba workflow kompilują `market_config.py`; Windows PyInstaller ma jawny hidden-import.
- PR #8 nadal wymaga świeżego, końcowego CI po ostatnich commitach; nie scalać przed success.

### Lokalny build Windows — 29.12.2026
`build_exe.bat` został zaktualizowany: wymaga Tesseract z `eng` i `pol`, instaluje zależności, kompiluje wszystkie moduły (w tym `market_history.py` i `market_config.py`), uruchamia pełny unittest suite, a dopiero potem tworzy folder PyInstaller z dołączonym Tesseract OCR i `START-HERE.txt`. Skrypt kończy się błędem przed budowaniem, jeśli kontrola składni/testy nie przejdą.
Eksport backupu najpierw zapisuje aktualne wartości kontrolek GUI, więc zmienione, ale jeszcze niezapisane suwaki i checkboxy trafiają do kopii.


## Dodatkowy zapis rozmowy — 29.12.2026, pełna diagnostyka onboardingowa

Użytkownik doprecyzował oczekiwany workflow: po uruchomieniu aplikacja prosi o zgodę na ekran; użytkownik otwiera rynek LIFESTEALPVP; bot rozpoznaje rynek i siatkę, powoli najeżdża na pierwsze czytelne przedmioty i odczytuje tooltipy (nazwa, enchanty, statystyki, naprawy, cena, sprzedawca, czas wygaśnięcia, kolor nazwy). Dopiero po sukcesie użytkownik może dodawać przedmioty/filtry i kliknąć START.

Zaimplementowano na branchu `feature/automatic-market-onboarding-diagnostics`:
- nowy przycisk **URUCHOM PEŁNĄ DIAGNOSTYKĘ RYNKU**;
- auto-detekcję rynku i siatki 9×4;
- wybór maksymalnie czterech czytelnych ofert z OCR kart;
- powolne hoverowanie kursorem po środku każdej wybranej karty;
- OCR tooltipa i walidację, że jego nazwa oraz cena pasują do karty;
- wymóg co najmniej trzech zgodnych tooltipów i co najmniej jednego odczytu sprzedawcy;
- zapis profilu rynku oraz blokadę Item Registry i START do czasu zaliczenia diagnostyki;
- unieważnienie profilu po zmianie rozdzielczości, cofnięciu zgody lub resecie siatki.

Proces nie klika ofert i nie kupuje. Nadal potrzebna jest rzeczywista walidacja na screenie rynku użytkownika. Nie wysyłać artefaktów CI jako finalnego EXE.

### Automatyczny start diagnostyki
Po starcie aplikacji wyświetla się prośba o zgodę na przechwytywanie ekranu. Po zaakceptowaniu pełna diagnostyka rozpoczyna się automatycznie po krótkiej chwili — użytkownik powinien mieć już otwarty rynek LIFESTEALPVP. Przycisk w zakładce Skaner rynku pozostaje jako ręczna próba ponowna. Jeśli rynek nie jest otwarty, siatka lub tooltipy nie zostaną potwierdzone i Item Registry/START pozostają zablokowane.


### Dodatkowe utwardzenie diagnostyki
Po przeglądzie kodu wykryto, że wynik tooltipa mógł być oznaczony jako poprawny niezależnie od confidence OCR. Dodano próg 55% zarówno w walidacji próbki, jak i przy budowie profilu gotowości oraz testy regresyjne. Aktualne testy CI muszą zostać ponownie uruchomione dla nowego HEAD.


### Kontynuacja 29.12.2026 — zabezpieczenia zakupu
- PR #9 został scalony po sukcesie Python Checks i Windows Build. Merge commit: `c677b0b6458e1d4863e6e504a47e791ec096e567`.
- Dodano `market_purchase_flow.py` — bramkę autoryzacji zakupu, która niczego nie klika. Wymaga jawnego włączenia auto-buy, zgodnej nazwy i ceny, zweryfikowanego tooltipa, sprzedawcy, przejścia filtrów oraz dwóch stabilnych odczytów dialogu zakupu (zielony po lewej, czerwony po prawej).
- Dodano `tests/test_market_purchase_flow.py` i uwzględniono moduł w kompilacji/testach Python oraz Windows PyInstaller.
- HEAD `7dffd1486d4b83ab01f38e33f90d068da3f67922`; Python Checks `52557513679` i Windows Build `52557513618` są uruchomione. Czekają na zakończenie.
- Nie ma jeszcze automatycznego klikania oferty ani zielonego potwierdzenia. Weryfikacja ekwipunku istnieje jako osobny helper dwóch klatek, ale nie jest połączona z zakupem. Powrót do NPC również nie jest zaimplementowany.
- Potrzebny jest prawdziwy zrzut diagnostyczny rynku Roblox do walidacji OCR i siatki.

## Auto-buy integration checkpoint — 29.12.2026
- `main.py` imports and uses `authorize_purchase` from `market_purchase_flow.py` in the actual scan path.
- New Settings opt-in checkbox `WŁĄCZ AUTOMATYCZNY ZAKUP`; default is OFF and persisted locally. Confirm Delay slider is enabled only while the explicit opt-in is on.
- Every START with the persisted opt-in enabled now shows a separate session-specific warning/confirmation (default answer No); continuous scan wording accurately states that auto-buy can execute at most one purchase and then stop.
- For a candidate, the scanner re-hovers the card and requires tooltip OCR confidence >= 85%, a parsed item and price, a recognized seller, and `tooltip_matches_card` agreement. It then requires `matches_rule` against a candidate rule.
- It clicks the listing only after tooltip verification, captures the confirmation dialog twice with matching desktop origin and dimensions, and calls the existing fail-closed authorization gate. That gate checks explicit opt-in, exact expected item, card/tooltip price agreement, seller, all rule filters, stable dialog confidence, green confirm, and red back with green on the left.
- If initial authorization fails, it does not click confirm and stops scanning. If authorization passes, it waits Confirm Delay, takes a fresh third dialog capture, and re-runs the authorization gate against the second and third captures immediately before clicking only the freshly detected green control. Any changed screen, geometry, OCR or control position cancels the click. It then stops scanning after one transaction.
- After confirmation, user is asked to open the Roblox inventory manually, hover the purchased item to expose its name tooltip, and return to the app. The app captures two frames and calls `analyse_inventory_stable`; only an exact item name seen in both frames with the inventory anchor is added to the purchase ledger. If verification fails or is skipped, no purchase is recorded as successful.
- Important remaining limits: no automated inventory-key press (game controls not assumed), no automatic NPC return, no repeated purchase loop, and no validation against a real Roblox screenshot yet. Auto-buy remains opt-in and should be tested manually with a low-value item first.


## Guided market resume — 29.12.2026
- PR #10 „Wire fail-closed visible auto-buy and inventory verification” scalony do main; merge commit `2191146a65c817e842f6e886699b16e6601d7ca6`.
- Python Checks run `52559357374` SUCCESS; Windows Build run `52559357361` SUCCESS. To walidacja kodu/packagingu, nie końcowy release.
- Auto-buy jest opt-in i domyślnie OFF. Ścieżka wymaga tooltip OCR >=85%, zgodności nazwy/ceny z kartą, sprzedawcy, aktywnej reguły, dwóch stabilnych odczytów dialogu i trzeciego świeżego odczytu bezpośrednio przed kliknięciem zielonej kontrolki.
- Po jednym zakupie skaner zatrzymuje się. Użytkownik ręcznie otwiera ekwipunek, najeżdża na kupiony item, a aplikacja potwierdza dokładną nazwę w dwóch klatkach przed dopisaniem do rejestru.
- Nowy branch `feature/guided-market-resume`: po pozytywnej weryfikacji pyta, czy kontynuować. Użytkownik ręcznie wraca do NPC, otwiera rynek, przełącza się do aplikacji i potwierdza wznowienie. `start_scan()` ponownie waliduje rynek/profil/siatkę przed następną sesją. Bez automatycznego klikania NPC i bez zgadywania klawisza interakcji.
- PR #11 obejmuje tę zmianę i aktualizację README/handoff. Nadal nie ma walidacji na rzeczywistym zrzucie Roblox. Wymagane: screenshot rynku, tooltipów, przycisków stron, dialogu zakupu i ekwipunku z docelowego ekranu; przetestować na taniej ofercie.


## Nowe polecenie użytkownika — 29.12.2026
„Testy sam przeprowadze Dopracowanie masz zrobić Powórt też masz zrobić Test całego cyklu to chyba ja mam zrobić nwm No i build ty zrobisz więc lecisz z tym bossie. Zrób zapis chatu.”
Ustalenia:
- Użytkownik sam wykona testy na prawdziwym Robloxie, w tym test całego cyklu. Nie pytać ponownie o screeny na tym etapie.
- Ode mnie: dopracowanie automatycznego zakupu, implementacja powrotu do NPC/ponownego otwarcia rynku, testy jednostkowe/CI, aktualizacja handoffów i finalny Windows EXE po zakończeniu prac.
- PR #11 został scalony: merge 80aebcc671f0e9a9f662931fdc48f34ed7696478, Python Checks 52564593449 SUCCESS, Windows Build 52564593419 SUCCESS (kontrolny).
- Nowy branch: feature/verified-npc-auto-return.
- Implementacja powrotu: punkt NPC wybierany kliknięciem na zrzucie normalnego widoku świata; zapis wiąże punkt z rozdzielczością i origin monitora. Po weryfikacji inventory user zamyka inventory i zatwierdza powrót. App klika punkt tylko raz, następnie wymaga dwóch odczytów OCR potwierdzających rynek. Bez ruchu postaci/kamery, bez ponawiania kliknięcia przy niepowodzeniu. Checkbox domyślnie OFF.
- Auto-buy pozostaje opt-in i OFF domyślnie. Wewnętrzny restart po pozytywnym powrocie nie pyta ponownie o zgodę na auto-buy, bo user zaakceptował ją na początku bieżącej sesji.
- Użytkownik ma sam sprawdzić pełny cykl na żywej grze. Artifact z PR nie jest finalnym wydaniem; finalny EXE przekazać dopiero po zakończeniu implementacji i CI.


### Dodatkowe utwardzenie auto-buy i kalibracji NPC — 29.12.2026
- Dwa niezależne odczyty tooltipa przed kliknięciem oferty muszą zgodnie potwierdzić item, cenę i sprzedawcę; następnie aplikacja robi świeży pełnoekranowy odczyt i sprawdza widok rynku oraz pochodzenie pulpitu.
- Kalibracja NPC wymaga potwierdzenia, że użytkownik zamknął rynek/ekwipunek i ma NPC widocznego w zwykłym widoku świata.


## Purchase race guard — 29.12.2026
- Before clicking a listing, the app now re-reads all visible cards from a fresh full-desktop capture and compares the exact original slot against the current slot.
- The guard requires the same normalized full item name, price within one cent, and matching title color whenever the original color was known. Missing/ambiguous OCR or any mismatch stops the scan without clicking the listing or confirmation button.
- This closes a stale-coordinate race where a listing could be bought by another player or the market page could change while tooltip OCR was running.
- Added unit tests for same-slot success, changed item, changed price, changed title color, and unreadable cards. Live Roblox validation remains the user's task; auto-buy remains opt-in and OFF by default.

- Final card revalidation OCR reads only the candidate's one grid slot instead of all 36 cards, reducing the time between the last screenshot and the listing click while preserving fail-closed behavior.


## Dodatkowy przegląd po PR #13 — fokus okna Roblox
- Wykryto ryzyko: po screen capture kod robił `showNormal()`, `raise_()` i `activateWindow()`, co mogło przejąć fokus z Roblox przed hoverem/kliknięciem kontrolki.
- Na branchu `fix/preserve-roblox-foreground-during-scan` zmieniono przywracanie okien tak, aby nie wymuszało aktywacji. Okno aplikacji wraca do widoczności, ale Roblox zachowuje pierwszy plan; jawne STOP nadal aktywuje aplikację.
- Commit: `495ea26a0ddc5d2426ce64683cc5f1ef590b1cac`. Czeka na Python Checks, Windows Build i review.
