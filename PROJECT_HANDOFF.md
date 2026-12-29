# Kosa AutoMarket — pełny zapis projektu i przekazanie kontekstu

Ostatnia aktualizacja: 29.12.2026

## Repozytorium i zasady pracy
- Repozytorium: https://github.com/Lizqk054319/jebacklannemos
- Gałąź robocza: `main`.
- Aplikacja: osobny program Windows 11 `.exe` do widocznego rynku w Roblox LIFESTEALPVP (Kofi Studios).
- Użytkownik oczekuje pracy bezpośrednio w repozytorium. Nie wysyłać wersji pośrednich, testowych ani częściowych EXE. Nie opisywać postępów zamiast pracy. Do użytkownika wracać z konkretnym rezultatem.
- Gotowe wydanie przekazać dopiero po wdrożeniu i testach kompletnego uzgodnionego zakresu. Zawsze podać link do konkretnego GitHub Actions run/artifact.
- Nie twierdzić, że działa coś, co nie zostało wdrożone i sprawdzone. Nie sugerować, że można widzieć ekran Roblox na komputerze użytkownika.

## Cel i sposób działania
1. Przy pierwszym użyciu aplikacja prosi o zgodę na przechwytywanie ekranu.
2. Po zgodzie rozpoznaje widok rynku w całym widocznym pulpicie Roblox. OCR jest lokalny.
3. Diagnostyka odróżnia rynek od ekwipunku, skrzyni, sprzedaży/wystawionych przedmiotów. Nie powinna uznawać lupy/wyszukiwarki, sortowania ani zakładki wystawiania za oferty.
4. Rynek ma siatkę ofert 9 kolumn × 4 rzędy.
5. Przyciski nawigacji: zielony = następna strona; czerwony = poprzednia strona. W grze użytkownik opisał czerwony przycisk jako dwa sloty w lewo od zielonego. Sortowanie otwiera czerwony przycisk przypominający repeater; opcje: Najnowsze, Najstarsze, Najtańsze, Najdroższe.
6. Karta/tooltip oferty może zawierać nazwę itemu, enchanty, statystyki vanilla, Naprawy, cenę (np. 1.1k), sprzedawcę, czas wygaśnięcia i tekst kliknięcia zakupu.
7. Ekran potwierdzenia: zielona wełna po lewej „Potwierdź zakup”, czerwona po prawej „Wróć”. Nigdy nie klikać czerwonej kontrolki.
8. Po zakupie należałoby zweryfikować item w ekwipunku; samo zamknięcie rynku nie dowodzi sukcesu. Przy braku itemu wyświetlić alert o zdjętej/wykupionej ofercie i bezpiecznie wrócić do rynku.
9. Overlay: nick Roblox, saldo, liczba kupionych przez aplikację przedmiotów, bilans plus/minus.
10. Filtry: item/typ, maksymalna cena, wymagane enchanty i poziomy, liczba napraw, domyślne ignorowanie kolorowych/custom nazw, dokładna nazwa i kolor nazwy.
11. Analiza cen powinna korzystać z porównywalnych ofert, mediany, min–max/rozrzutu, liczby próbek i świeżości, a nie jednej przypadkowej ceny.
12. UI ma być nowoczesne, ciemne, fioletowe/pixel-terminal, inspirowane screenem BK-RYNEK v2.2: CONFIG / ITEM REGISTRY, ACTIVE, START/STOP, Settings/HUD, suwaki Refresh Rate, Confirm Delay, Restart Delay, Action Delay, lista BUYING/SELLING, ADD ITEM. Nie umieszczać linku bkubiak.dev/mods.

## Dokładny opis oferty i zakupu przekazany przez użytkownika
Tooltip oferty: nazwa itemu, enchanty, statystyki vanilla, Naprawy i numer, cena, sprzedawca, czas wygaśnięcia, „Kliknij, aby kupić”.
Po kliknięciu oferty ekran potwierdzenia pokazuje duży item pośrodku, zieloną wełnę „Potwierdź zakup” oraz cenę/sprzedawcę/tekst „Kliknij, aby kupić”; czerwona wełna po prawej to „Wróć” z tekstem „Kliknij, aby wrócić!”.
Po potwierdzeniu rynek się zamyka, item powinien trafić do ekwipunku. Dopiero odczyt itemu w ekwipunku może potwierdzić sukces.

## Potwierdzone księgi LIFESTEALPVP
Użytkownik potwierdził dokładnie sześć nazw:
- Niepodpalenie
- Szybkość
- Spowolnienie
- Wytrzymałość
- Otrucie
- Obrażenia krytyczne

Nie utożsamiać ich z nazwami z Anarchia.gg. Osobna, niepotwierdzona mapa tekstur (8 kolorów) nie może być automatycznie uznana za mapę ksiąg LIFESTEALPVP.

## Aktualna architektura i pliki
- `main.py`: aplikacja PySide6; dashboard, skaner, filtry, konto/overlay, historia/ceny, ustawienia, kalibracja, diagnostyka, timer skanowania i odświeżania.
- `market_core.py`: Listing, parser tooltipów, ceny, matching reguł, klucze porównywalności i podsumowania mediany/min/max wraz z datą najnowszej i najstarszej próbki.
- `market_capture.py`: przechwytywanie ekranu/regionów i OCR.
- `market_vision.py`: OCR całego pulpitu, anchor-y rynku i wykluczenia innych widoków.
- `market_grid.py`: eksperymentalna, konserwatywna detekcja regularnej siatki 9×4 po potwierdzeniu rynku.
- `market_cards.py`: OCR widocznych kart bez hoverowania; tytuł, cena i kolor nazwy; nieczytelne karty pomijane.
- `market_navigation.py`: detekcja pojedynczej czerwonej i zielonej kontrolki na dole ekranu.
- `market_purchase.py`: tylko odczytowa diagnostyka ekranu potwierdzenia; wymaga polskich etykiet i właściwego układu kolorów; niczego nie klika.
- `market_enchants.py`: katalog sześciu potwierdzonych ksiąg.
- `tests/`: testy jednostkowe parsera, OCR kart, siatki, nawigacji, zakupu i enchantów.
- `.github/workflows/python-checks.yml`: kompilacja modułów i testy.
- `.github/workflows/windows-build.yml`: budowa Windows przez PyInstaller, Tesseract OCR dołączany do paczki.

## Co obecnie jest wdrożone
- Ciemne wielozakładkowe GUI.
- Zgoda na przechwytywanie ekranu i lokalny OCR.
- Diagnostyka prawdopodobnego widoku rynku i wykluczenia ekwipunku/skrzyni/sprzedaży.
- Eksport raportu diagnostycznego: screenshot pulpitu + JSON z pozycjami OCR, w katalogu %APPDATA%/KosaAutoMarket/diagnostics.
- Eksperymentalna automatyczna detekcja siatki 9×4. Wymaga potwierdzenia rynku i mocnego powtarzalnego układu 10 pionowych oraz 5 poziomych granic; przy niepewności odmawia zapisu współrzędnych. Jest przetestowana na syntetycznych obrazach, nie na realnym screenie gry.
- Ręczna kalibracja siatki pozostaje fallbackiem.
- OCR widocznych kart po jednorazowym przechwyceniu całej siatki; nazwy i ceny bez poruszania kursorem.
- Hover tooltipu tylko dla kandydata, który przeszedł podstawowy filtr i wymaga sprawdzenia enchantów/napraw.
- Tryb ciągły: skan 9×4, zielony przycisk, ponowna detekcja, czerwony przycisk, ponowienie cyklu. Przy niejednoznacznych kontrolkach zatrzymuje się.
- Oddzielne odświeżanie zielony → czerwony.
- Filtry dokładnej nazwy, ignorowania kolorowych/custom nazw (domyślnie), koloru nazwy.
- Historia ofert i porównywalne grupy cen z medianą, minimum, maksimum, liczbą próbek i datą najnowszej próbki; nazwa koloru jest częścią klucza. Starsze wpisy bez daty nie otrzymują sztucznej daty.
- Overlay z nickiem/saldem/bilansem wpisywanymi ręcznie; historia zakupów dopisywana ręcznie.
- Parser cen odrzuca m.in. statystyki ataku jako ceny (test regresyjny).
- Diagnostyka ekranu potwierdzenia zakupu jest fail-closed i read-only.

## Czego NIE ma jeszcze i nie wolno oznaczać jako gotowe
- Pełna, niezawodna automatyczna detekcja rynku/siatki na prawdziwym ekranie gry — brak walidacji na rzeczywistym screenie użytkownika.
- Automatyczny zakup: nie ma klikania oferty, bezpiecznego kliknięcia zielonej wełny ani potwierdzenia zakupu.
- Weryfikacja zakupionego itemu w ekwipunku i ponowne otwarcie rynku przez NPC.
- Automatyczne pobieranie nicku/salda/zakupów z konta Roblox; użytkownik wpisuje te dane ręcznie.
- Walidacja OCR kolorów/enchantów i przycisków na rzeczywistym UI użytkownika.
- Pełny redesign UI 1:1 według referencji BK-RYNEK v2.2.

## Bezpieczeństwo i ograniczenia
- Tylko zwykłe, widoczne interakcje UI.
- Bez wstrzykiwania kodu, manipulowania pamięcią Roblox, ukrytych RemoteEvents, kradzieży danych lub obchodzenia zabezpieczeń.
- Zakup musi być fail-closed: brak jednoznacznego rozpoznania obu przycisków i ich etykiet = brak kliknięcia.
- Nie wymyślać współrzędnych przycisków/NPC ani układu UI.
- OCR zależy od rozdzielczości, skali, kontrastu i fontu; syntetyczne testy nie zastępują walidacji w grze.
- Nick/saldo/bilans nie są pobierane z konta Roblox.

## GitHub Actions — stan z 28.12.2026
Najnowszy sprawdzony commit przed zmianami workflow: `48bbabb9da6a6fc430bcc1679c7622553435e410`.
- Python Checks run `52381241782`: completed / success.
- Build Windows app run `52381241893`: completed / success.
- Artifact `KosaAutoMarket-Windows`, ID `18084304956`, rozmiar 366,970,104 bajtów, ważny do 28.03.2027.
- ZIP artefaktu został sprawdzony: zawiera `KosaAutoMarket.exe`, `START-HERE.txt` i katalog `_internal` z Tesseract OCR.
- Ten artefakt nie jest kompletną wersją funkcjonalną, ponieważ automatyczny zakup i weryfikacja ekwipunku nie są wdrożone. Nie wysyłać go jako finalnego wydania.

### Dlaczego część wcześniejszych Actions jest czerwona
To historyczne runy dla wcześniejszych commitów, nie aktualny stan gałęzi. Logi wskazały błędy składniowe:
- `market_cards.py:145`: niedomknięte `CardWord(...)` — później poprawione w kolejnym commicie.
- `main.py:503`: błędny klucz słownika `repairs` — później poprawiony.
- Wcześniejszy Windows build zatrzymał się na błędzie składni w `main.py`; kolejne commity poprawiły kod.
Najnowsze Python Checks i Windows Build przechodzą pomyślnie. GitHub zachowuje czerwone historyczne runy; nie oznacza to, że aktualny commit nadal jest zepsuty.

## Zapis postępu — 28.12.2026, późny wieczór
- Commit bazowy: `33139b6e386534d62e3a7ec4ed4d42e05e48530c`.
- Python Checks run `52388217097` (#103): completed / success; kompilacja i komplet testów jednostkowych przeszły.
- Windows Build run `52388217219` (#102): w trakcie budowania EXE w chwili ostatniej kontroli; nie traktować jako finalnego wydania.
- Wykonano dodatkowy audyt OCR tooltipa: wcześniej nieudany tooltip mógł pozostawić w pamięci dane z karty i przejść do zapisu, mimo że kandydat wymagał enchantów/napraw. Zabezpieczenie dodane w kolejnym commicie: wymagane jest zgodne rozpoznanie nazwy oraz ceny karty i tooltipa; w przeciwnym razie oferta jest pomijana.
- Nowa funkcja `tooltip_matches_card` ma testy dla zgodnego odczytu, innej nazwy, innej ceny i pustych danych.
- Ostatnia kontrola automatyczna po tej zmianie powinna obejmować Python Checks i Windows Build; dopiero ich wyniki potwierdzają stan commita.

## Zapis postępu — kontynuacja 28.12.2026
- Build Windows z commita `efeaf3b4a56180e63f9c5c77d95fbc085f62f971` zakończył się sukcesem. Artifact `KosaAutoMarket-Windows` istnieje w runie `52388722897`, ale jest to build kontrolny, nie finalne wydanie.
- Python Checks run `52388722925` zakończył się sukcesem: kompilacja i komplet testów przeszły.
- Dodano weryfikację rzeczywistej zmiany strony przed kliknięciem czerwonego przycisku w trybie ciągłym. OCR porównuje pozycje ofert przed i po kliknięciu zielonego; jeśli nie widać co najmniej kilku zgodnych zmian, cykl jest zatrzymywany i czerwony przycisk nie jest klikany.
- Po kliknięciu czerwonego przycisku aplikacja ponownie porównuje widoczne oferty ze stroną bazową. Następny skan rozpoczyna się dopiero po potwierdzeniu powrotu.
- Dodano testy sygnatur stron: odrzucanie braku zmian, zbyt małej liczby czytelnych kart i niewłaściwego powrotu.
- To nadal nie jest walidacja na prawdziwym ekranie Roblox. OCR musi zostać sprawdzony na rzeczywistym rynku przed użyciem automatyzacji.

## Kolejny etap — weryfikacja ekwipunku
- Dodano moduł `market_inventory.py`: potwierdza item wyłącznie wtedy, gdy OCR widzi jednocześnie etykietę Ekwipunek/Inventory i dokładną, ciągłą sekwencję słów oczekiwanej nazwy.
- Dodano testy negatywne dla braku ekwipunku, częściowej nazwy i przestawionej kolejności słów.
- W GUI dodano ręczny test diagnostyczny dla nazwy zaznaczonego filtra (albo pierwszego aktywnego filtra). To jeszcze nie jest automatyczna weryfikacja zakupu po kliknięciu; wymaga walidacji na rzeczywistym ekranie Roblox.
- Workflow kompilacji obejmuje nowy moduł.

## Priorytety dalszej pracy
1. Dalsza analiza i poprawa jakości OCR/siatki oraz bezpiecznego skanowania.
2. Testy regresyjne dla wszystkich parserów, filtrów, nawigacji i rozpoznawania przycisków.
3. Przebudowa UI do uzgodnionego wyglądu.
4. Projekt bezpiecznego zakupu dopiero po wiarygodnym rozpoznaniu rzeczywistego dialogu i sposobu weryfikacji ekwipunku; bez zgadywania pozycji.
5. Automatyczna weryfikacja ekwipunku i obsługa powrotu do NPC tylko po znalezieniu wiarygodnego, widocznego UI flow.
6. Finalny build Windows dopiero po ukończeniu i testach całego zakresu.

## Preferencje użytkownika
- Pisz po polsku, krótko i konkretnie.
- Nie raportuj każdej czynności ani nie opowiadaj „co teraz zrobiłeś”.
- Samodzielnie diagnozuj i naprawiaj czerwone Actions.
- Nie wysyłaj wersji pośrednich/testowych.
- Użytkownik chce gotowy kompletny EXE i bezpośredni link do finalnego artifactu.


## Zapis postępu — 29.12.2026
- Sprawdzono poprzednie Actions: Python Checks run `52390868198` — success; Windows Build run `52390868158` — success. Artefakt Windows ID `18089309815` istnieje, ale jest to stary build kontrolny z 28.12.2026, a nie finalna wersja.
- W gałęzi `work/stable-purchase-dialog` przygotowano PR #2: https://github.com/Lizqk054319/jebacklannemos/pull/2.
- Dodano `purchase_dialogs_stable`: wymaga dwóch kolejnych rozpoznań dialogu, zgodnych etykiet, zielonej/czerwonej kontrolki, confidence >= 0.85 oraz niewielkiej różnicy położenia i bounds.
- Diagnostyka zakupu w GUI robi dwa przechwycenia z krótkim odstępem i zgłasza dialog tylko wtedy, gdy oba odczyty są stabilne. Nadal niczego nie klika.
- Dodano testy pozytywne i negatywne stabilności dialogu.
- W niezależnym trybie odświeżania stron dodano weryfikację, czy OCR faktycznie zobaczył zmianę strony po zielonym przycisku oraz powrót do strony bazowej po czerwonym. W razie niezgodności zatrzymuje się.
- Przechwytywanie sygnatur strony ukrywa okna aplikacji i overlay, aby nie mogły zasłaniać kart rynku ani wpływać na OCR.
- Weryfikacja itemu w ekwipunku została zaostrzona: dokładna sekwencja słów musi być spójna przestrzennie na jednej linii, z testami odrzucającymi odległe słowa i różne wiersze.
- PR #2 otrzymał udany Python Checks run `52522211284` dla wcześniejszego head commita `e1cdc3e905a8439360b53b96d8f40c4da1776b84`. Po tym runie dodano dalsze commity z poprawą odświeżania i OCR ekwipunku; ich najnowszy stan wymaga ponownego potwierdzenia CI przed scaleniem.
- Najnowszy commit gałęzi w chwili zapisu: `9bfbf6f34bf6eb561f7eccb205a89d388aaa2f9d`.
- Nadal brak automatycznego zakupu, automatycznego wykrycia i kliknięcia oferty, automatycznego powrotu do NPC oraz pełnej walidacji na rzeczywistym UI. Nie wysyłać obecnego artefaktu jako finalnego EXE.

### Dalsza kolejność
1. Uzyskać Python Checks dla najnowszego head PR #2; sprawdzić, czy wszystkie testy przechodzą.
2. Przejrzeć i naprawić ewentualne regresje, potem scalić PR.
3. Uruchomić Windows Build na aktualnym `main` i sprawdzić artifact.
4. Kontynuować automatyzację tylko w granicach widocznego UI, z fail-closed kontrolą i walidacją screenshotów rzeczywistej gry.
5. Ukończyć automatyczny zakup dopiero po uzyskaniu i sprawdzeniu rzeczywistego ekranu oferty, dialogu potwierdzenia i ekwipunku; bez zgadywania współrzędnych.
6. Zaktualizować GUI, dokumentację i komplet testów, następnie zbudować finalny EXE.


## Zapis postępu — 29.12.2026, kontynuacja
- PR #2 został scalony do `main` (merge commit `42f65f8f8177df9db36b1d3976e935bc2a057a22`).
- Python Checks dla head PR #2: run `52522459203` — success.
- Po scaleniu uruchomiły się nowe workflowy: Python checks run `52523211098` oraz Windows Build run `52523211125`; ich końcowy status należy sprawdzić przed uznaniem buildu za poprawny.
- Rozpoczęto etap analizy świeżości cen: Listing przechowuje znacznik czasu obserwacji, a podsumowanie porównywalnych ofert raportuje najnowszą i najstarszą próbkę. Starsze rekordy bez daty nie dostają wymyślonych timestampów.
- Dodano testy świeżości oraz rozszerzono tabelę analizy cen o datę najnowszej próbki.
- Ta zmiana jest na gałęzi work/price-freshness; wymaga CI przed scaleniem.


## Zapis postępu — 29.12.2026, automatyczny start skanera
- PR #3 „Track freshness of comparable market prices” został scalony do main jako squash commit `2126ef73523eeef7b0653027dfcc7c7f52fb1783`.
- W PR #3 dodano `Listing.observed_at`, świeżość próbek (najnowsza/najstarsza) w `price_summary`, kolumnę „NAJNOWSZA PRÓBKA” w tabeli cen i testy dla starych rekordów bez daty.
- Python Checks dla head PR #3 `f2d156b1521472cfa45d58f4c7024b3b907843c4` zakończył się sukcesem (run `52523486894`). Po scaleniu uruchomiły się nowe runy na main: Python Checks `52524480797` oraz Windows Build `52524480733`; w chwili zapisu były w trakcie.
- W gałęzi `feature/automatic-market-start-validation` zmieniono START: jeśli nie ma zapisanej siatki, aplikacja najpierw próbuje automatycznie wykryć rynek i siatkę 9×4. Ręczne zaznaczenie pozostaje wyłącznie awaryjnym fallbackiem.
- Przed każdym skanem aplikacja ponownie sprawdza OCR rynku na aktualnym pulpicie i czy zapisany prostokąt siatki mieści się w bieżącym przechwyceniu. Jeśli widok nie jest rozpoznany jako rynek albo siatka jest poza ekranem, skanowanie jest blokowane.
- Zmieniono etykietę przycisku na „START — AUTO WYKRYJ I SKANUJ RYNEK”; zaktualizowano README i instrukcję pierwszego uruchomienia.
- To nadal wymaga walidacji na rzeczywistym screenie gry: automatyczna detekcja granic 9×4 ma obecnie testy syntetyczne. Automatyczny zakup nadal nie istnieje i nie może być oznaczany jako gotowy.
- Następny krok: uruchomić Python Checks dla gałęzi feature, przejrzeć wynik, następnie PR do main. Po scaleniu sprawdzić Python Checks i Windows Build oraz artifact. Potem kontynuować walidację OCR kart/tooltipów i dopiero później bezpieczny flow zakupu.

- Dodatkowo pierwsze uruchomienie aplikacji wywołuje teraz zgodę na przechwytywanie ekranu po pokazaniu głównego okna (zapis zgody w ustawieniach; kolejne uruchomienia nie pytają ponownie). Zmiana znajduje się w commicie `cf3fb426302bec2df813edc5fa63889ffd5ce6c1`; wymaga ponownego CI dla najnowszego head PR #4.


## Zapis postępu — 29.12.2026, kontynuacja
- PR #4 „Auto-detect and validate the market when starting a scan” został scalony do `main` jako commit `817476b29ee94f5001af90504e75f928d72612dd`.
- Zmiana dodaje zgodę na lokalne przechwytywanie pulpitu przy pierwszym uruchomieniu (wybór zapisywany w ustawieniach), próbę automatycznego wykrycia siatki 9×4 po START bez zapisanej kalibracji oraz ponowną kontrolę rynku i granic siatki przed skanowaniem.
- Python Checks dla merge commit `817476b...` zakończył się sukcesem (run `52525540498`).
- Windows Build dla merge commit `817476b...` uruchomiony jako run `52525540528`; w chwili zapisu instalował zależności. Wynik i artifact wymagają ponownego sprawdzenia.
- PR #4 przeszedł dwa Python Checks na head `8bd186b5b6d46b8a1c650a2fb9aa7ff918c31f0d` (runy `52524802214` i `52524809417`), oba success.
- Automatyczna detekcja siatki nadal ma wyłącznie testy syntetyczne. Nie ma jeszcze screenshotu rzeczywistego rynku użytkownika, więc nie należy deklarować jej niezawodności.
- Automatyczny zakup nadal nie jest zaimplementowany. Rozpoznanie dialogu zakupu jest stabilizowane dwoma odczytami, ale pozostaje read-only.
- Następne kroki: zweryfikować Windows Build i artifact dla `52525540528`; kontynuować poprawę detekcji siatki/kart i pokrycia testami; zaplanować bezpieczny, fail-closed flow zakupu dopiero po uzyskaniu rzeczywistych screenshotów rynku, tooltipa, potwierdzenia i ekwipunku.


## Zapis postępu — 29.12.2026, automatyczny start i walidacja siatki
- PR #4 „Auto-detect and validate the market when starting a scan” scalony do `main` jako commit `817476b29ee94f5001af90504e75f928d72612dd`. Dwa Python Checks dla head PR #4 zakończyły się sukcesem (runy `52524802214`, `52524809417`).
- Pierwsze uruchomienie pyta o zgodę na lokalne przechwytywanie pulpitu; decyzja jest zapisywana w `%APPDATA%/KosaAutoMarket/settings.json`. START próbuje automatycznej detekcji 9×4, gdy nie ma zapisanej siatki, i przed startem sprawdza aktualny widok rynku oraz granice siatki.
- Dodano `market_start.py` z czystą funkcją `grid_bounds_in_capture`, która bezpiecznie przelicza współrzędne pulpitu na współrzędne obrazu i odrzuca puste/ujemne/wychodzące poza ekran obszary. Dodano sześć testów geometrii w `tests/test_market_start.py`.
- START używa teraz tego samego sprawdzenia granic. Każde przygotowanie OCR nowej strony ponownie sprawdza, czy ekran nadal jest rynkiem i czy zapisana siatka nadal mieści się w przechwyceniu; sygnatura strony również odrzuca nieprawidłowe granice.
- Uaktualniono workflowy Python i Windows, aby kompilowały i jawnie dołączały `market_start.py`; Windows Build ma teraz również jawny hidden import `market_inventory`. Plik START-HERE opisuje zgodę przy pierwszym uruchomieniu, przycisk START i ręczną kalibrację wyłącznie jako fallback.
- Na końcu tej serii zmian najnowszy commit kodu to `aa63ed7741282f34410a3ffedc89137767ca305d`; uruchomione dla niego runy Actions: Python Checks `52526037661`, Windows Build `52526037631`. Wyniki trzeba sprawdzić; wcześniejsze runy były anulowane przez nowsze commity.
- PR #4 jest scalony. Nie wysyłać artefaktu z wcześniejszego runu `52524480733` jako finalnego EXE — zawierał tylko wcześniejszy stan funkcji.
- Nadal brak walidacji na rzeczywistym screenshotcie użytkownika. Automatyczna detekcja siatki jest eksperymentalna. Dialog zakupu jest rozpoznawany stabilnie w trybie read-only; aplikacja nie klika jeszcze ofert ani zielonej wełny. Automatyczna weryfikacja ekwipunku i powrót do NPC po zakupie nie są zintegrowane.
- Następne kroki: doprowadzić najnowszy Python Checks i Windows Build do sukcesu, sprawdzić zawartość ZIP artefaktu, kontynuować testy OCR na rzeczywistych screenshotach i dopiero potem projektować/integrować fail-closed flow zakupu.


## Zapis postępu — 29.12.2026, polskie dane OCR
- Wykryto brak jawnego dołączenia polskiego pakietu językowego Tesseract w Windows Build. Aplikacja używa `eng+pol` w OCR; sama instalacja Tesseract przez Chocolatey nie gwarantuje obecności `pol.traineddata`.
- Workflow `.github/workflows/windows-build.yml` pobiera teraz oficjalny `pol.traineddata` z repozytorium `tesseract-ocr/tessdata_fast` do katalogu Tesseract przed budowaniem EXE. Ten katalog jest dołączany do paczki przez PyInstaller `--add-data`.
- `check_ocr()` w GUI weryfikuje teraz obecność obu wymaganych języków `eng` i `pol` i nie pozwala rozpocząć skanowania, jeśli któregoś brakuje; wyświetla czytelny błąd zamiast czekać na wyjątek w trakcie OCR.
- `market_capture.py` ma funkcję `missing_ocr_languages`; dodano `tests/test_market_capture.py` z czterema testami.
- Zmiany zapisane na main w commitach: workflow `6fc0b6b...`, walidacja GUI `0afe36a...`, helper OCR `a80f049...`, testy `20d3157...`, użycie helpera `40e55a2...`.
- Python Checks i Windows Build należy ponownie sprawdzić dla najnowszego main; poprzedni build run `52526107894` może zostać anulowany przez concurrency po nowych commitach. Nie udostępniać starszego artefaktu jako finalnego.
- Nadal brak walidacji na rzeczywistych screenshotach Roblox. Automatyczny zakup pozostaje wyłączony/read-only.


## Zapis postępu — 29.12.2026, przenośny Tesseract
- Dodatkowo wykryto ryzyko w paczce PyInstaller: sam plik `pol.traineddata` obok EXE nie wystarcza, jeśli Tesseract szuka danych językowych w swojej pierwotnej ścieżce instalacji.
- Dodano `tessdata_path_for_executable` do `market_capture.py`; przy teście OCR GUI ustawia `TESSDATA_PREFIX` na katalog `tessdata` obok używanego `tesseract.exe`, gdy taki katalog istnieje.
- Rozszerzono `tests/test_market_capture.py` o testy odnajdywania katalogu danych (istniejący/brakujący/niepodany executable).
- Workflow Windows instaluje i weryfikuje `eng` + `pol` przed budowaniem. Wymaga ponownego potwierdzenia CI dla najnowszego commita.

## Zmiana priorytetowa — 29.12.2026, historia cen rynku
- Zmieniono skaner tak, aby zapisywał do historii każdą czytelną kartę z rozpoznaną nazwą i ceną, a nie tylko oferty, które już pasowały do aktywnego filtra. Dzięki temu analiza mediany i rozrzutu może budować próbki z całego widocznego rynku.
- Jeśli filtr wymaga enchantów lub liczby napraw, nadal wymagany jest tooltip zgodny z nazwą i ceną karty. Gdy tooltip jest nieczytelny lub niezgodny, zapisujemy wyłącznie podstawową obserwację nazwy/ceny; taka obserwacja nie może spełnić filtra szczegółowego.
- Naprawiono również błąd, przez który wyłączony filtr mógł zostać uznany za dopasowany na etapie końcowej oceny szczegółowej.
- Dodano test regresyjny wyłączonego filtra.
- Commity: `404e407` (guard wyłączonego filtra), `8546ab9` (test), `d477d40` (pełniejsza historia ofert).
- Wymagane: potwierdzić Python Checks i Windows Build dla aktualnego HEAD. Nie wysyłać artefaktu jako finalnego.
- Priorytet dalszy: niezawodność odczytu ofert/tooltipów i bezpieczny przepływ zakupu; poboczne elementy GUI/overlay pozostawić na koniec.

## Kolejna poprawka priorytetowa — tożsamość ofert w historii (29.12.2026)
- Historia cen nie może scalać dwóch różnych slotów tylko dlatego, że mają identyczną nazwę i cenę, szczególnie gdy OCR kart nie zna jeszcze sprzedawcy.
- Dodano `listing_seen_key`: deduplikacja używa teraz stabilnego identyfikatora (sygnatura całej strony, indeks slotu) plus zawartości oferty. Ten sam slot na tej samej stronie nie jest dopisywany ponownie przy kolejnych cyklach, ale dwa identyczne itemy w różnych slotach zachowują się jako dwie próbki.
- Dodano testy dla identycznych ofert w różnych slotach i stabilnego klucza.
- Commity: `df69592` (helper), `e25431f` (test), `2e2b0b0` (integracja skanera).
- Weryfikacja wcześniejszego stanu: Python Checks run `52527844376` — success; Windows Build run `52527844385` — success; artifact `KosaAutoMarket-Windows` istnieje dla commita `14165f5`, ale jest buildem pośrednim i nie jest wydaniem finalnym.
- Nowszy kod wymaga ponownego uruchomienia obu workflowów i przejrzenia wyników.

## Deduplikacja historii cen — doprecyzowanie (29.12.2026)
- Klucz obserwacji opiera się teraz wyłącznie na stabilnej parze (sygnatura strony, indeks slotu), gdy ta tożsamość jest dostępna. Zmiany/odczytowe wahania sprzedawcy, enchantów lub liczby napraw nie tworzą kolejnych próbek dla tego samego slotu.
- Dwa identyczne itemy w różnych slotach nadal liczą się jako dwie osobne oferty/próbki.
- Test rozszerzono o przypadek, w którym OCR szczegółów różni się między odczytami tego samego slotu.
- Commity: `7fdfb5d` (stabilizacja klucza), `2584f08` (test).
- Ostatni kod do ponownego sprawdzenia workflowami: `2584f0877674b79457eaec4b0c37be15447e9e39`.


## Zapis postępu — 29.12.2026, rozszerzenie filtrów
- Dodano jawny tryb enchantów dla każdego filtra: Dowolne, Bez enchantów, Wymagane wybrane.
- Tryb „Bez enchantów” wymaga czytelnego tooltipa i odrzuca itemy z jakimkolwiek rozpoznanym enchantem. Tryb „Wymagane wybrane” odrzuca pustą listę wymagań oraz brak dowolnego wskazanego enchantu; nieznany tryb również odrzuca ofertę.
- Stare konfiguracje zachowują zgodność: istniejąca niepusta lista enchantów jest interpretowana jako wymagane, pusta jako dowolne.
- Karty z trybem „Bez enchantów” lub „Wymagane wybrane” trafiają do selektywnego hovera tooltipa; sam OCR karty nie może udowodnić braku enchantów.
- W tej samej aktualizacji naprawiono filtr liczby napraw równej zero: wartości 0 są teraz odróżniane od braku warunku.
- Walidacja CI: 70 testów przeszło przed zmianą trybów enchantów; nowy zestaw testów obejmuje oba tryby, pustą listę wymagań i nieznaną wartość. Kolejny run CI musi potwierdzić najnowszy commit.

## Zapis postępu — 29.12.2026, tryby enchantów i walidacja CI
- GUI filtrów ma teraz jawny wybór trybu enchantów: „Dowolne”, „Bez enchantów” oraz „Wymagane wybrane”. Ustawienie jest zapisywane razem z regułą i widoczne w tabeli filtrów.
- Zachowano zgodność ze starszymi konfiguracjami: niepusta lista enchantów oznacza tryb wymaganych enchantów, a pusta lista oznacza dowolne.
- Dla trybu „Bez enchantów” parser tooltipa zapisuje nierozpoznane linie jako `unknown_details`; warunek jest spełniony wyłącznie po zweryfikowanym tooltipie zawierającym nazwę i cenę oraz bez rozpoznanych i nierozpoznanych szczegółów. Nieczytelny tooltip nie może zostać uznany za brak enchantów.
- Parser ignoruje tekst instrukcji zakupu („Kliknij, aby kupić” i odpowiedniki), aby nie traktować go jako nieznanego enchantu.
- Dodano testy dla trzech trybów, pustych wymagań, nieznanych linii tooltipa, niezweryfikowanego tooltipa i instrukcji zakupu.
- Python Checks: run `52532677035` — SUCCESS. Windows Build: run `52532677015` — SUCCESS dla commita `c34628a9ddeab6fe3a544d12cb1221a3268944b4`.
- Artefakt kontrolny `KosaAutoMarket-Windows` istnieje (run `52532677015`, artifact ID `18148987715`, SHA-256 `5cbbe82a231099552ff954b6e19d58a127ef93f57c277cd479e23dc2a702e40b`). To build walidacyjny, NIE finalne wydanie dla użytkownika — nie udostępniać jako ukończonego programu.
- Nadal brak walidacji na rzeczywistych screenshotach Roblox. Automatyczny zakup, potwierdzanie zielonej wełny, kontrola ekwipunku po zakupie i automatyczny powrót do NPC nie są ukończone. Nie oznaczać projektu jako gotowego.
- Priorytet kontynuacji: najpierw rzeczywista walidacja OCR/siatki/kart/tooltipów oraz bezpieczny przepływ transakcji z weryfikacją wyniku; dopiero potem elementy poboczne GUI. Użytkownik wymaga wyłącznie kompletnego, przetestowanego finalnego EXE i nie chce wiadomości statusowych ani buildów pośrednich.
- Ważne ograniczenie pracy: nie ma uruchomionego procesu działającego w tle po zakończeniu odpowiedzi. Każda kolejna porcja pracy wymaga aktywnej tury/narzędzi; nie wolno twierdzić, że projekt będzie sam kontynuowany po zakończeniu tury.


## Poprawka izolacji sesji skanera — 29.12.2026
- Wykryto błąd: `self.seen` (klucze deduplikacji ofert) było inicjalizowane tylko przy uruchomieniu aplikacji i nie było czyszczone po kolejnym naciśnięciu START. Po ponownym skanowaniu tej samej strony oferty mogły być całkowicie pomijane jako już widziane, mimo że rozpoczęła się nowa sesja.
- Na gałęzi `fix/reset-scan-deduplication` dodano czyszczenie zbioru tuż przed rozpoczęciem każdej jawnej sesji START. Deduplikacja nadal działa w obrębie pojedynczej sesji i cykli odświeżania.
- Zmiana wymaga Python Checks oraz przeglądu przed scaleniem. Nie zmienia automatycznego zakupu; zakup pozostaje wyłączony.

- Uzupełnienie walidacji PR: workflow `windows-build.yml` uruchamia teraz Windows packaging również dla pull requestów kierowanych do `main`, dzięki czemu zmiany można sprawdzić w rzeczywistym środowisku Windows przed scaleniem. Artefakt z PR jest wyłącznie kontrolny i nie jest wydaniem dla użytkownika.


## Stabilizacja odczytu ekwipunku — 29.12.2026
- Dodano `analyse_inventory_stable`: pozytywny wynik wymaga dwóch kolejnych zrzutów o identycznych wymiarach, rozpoznania ekwipunku w obu oraz zgodnego, dokładnego ciągu tokenów nazwy itemu.
- Diagnostyczny przycisk w GUI wykonuje teraz dwa odczyty oddzielone krótkim odstępem i odrzuca wynik, jeśli zmieniła się pozycja przechwytywanego pulpitu.
- Dodano testy dla braku itemu w drugim kadrze, zgodnego odczytu, rozbieżnych tokenów i zmiany rozmiaru zrzutu.
- To nadal diagnostyka tylko do odczytu. Nie jest to automatyczna weryfikacja po zakupie, bo automatyczne kliknięcie zakupu i pełny przepływ transakcyjny pozostają nieaktywne.

## Zapis rozmowy i postępu — 29.12.2026, sesja GUI / pełnego zakresu

### Żądanie użytkownika
Użytkownik polecił kontynuować projekt całościowo, nie tylko najważniejsze moduły: dopracować GUI i pozostałe elementy aplikacji oraz zapisać rozmowę. Nadal obowiązują wcześniejsze warunki:
- nie wysyłać pośrednich/testowych EXE;
- finalny Windows EXE dopiero po ukończeniu całego uzgodnionego zakresu i testach;
- nie deklarować gotowości funkcji bez weryfikacji;
- pracować bezpośrednio w repozytorium i aktualizować ten plik jako trwały handoff;
- używać wyłącznie zwykłych, widocznych interakcji UI Roblox; bez pamięci procesu, wstrzykiwania kodu, ukrytych RemoteEvents i obchodzenia zabezpieczeń.

### Zweryfikowany stan PR #6
- PR #6 „Require stable two-frame inventory verification” został scalony do `main` metodą squash.
- Head PR przed scaleniem: `d45c0d6abed93ebcc0ac68d53ba96051e5e7ff29`.
- Merge commit: `1268fc1211b2d8e76d48b95d75ea2c171073f161`.
- Windows Build dla PR #6, run `52539712115`: completed / success. Wszystkie kroki, w tym testy, PyInstaller, instrukcja i upload artifact, zakończone sukcesem.
- Artifact kontrolny `KosaAutoMarket-Windows`, ID `18151623088`, 369,026,257 bajtów. To build walidacyjny PR, NIE finalne wydanie. Nie wysyłać go użytkownikowi jako gotowego programu.
- Weryfikacja inventory wciąż jest tylko diagnostyczna/read-only; nie jest podłączona do automatycznej transakcji.

### Przebudowa GUI — gałąź robocza
- Utworzono branch `feature/gui-command-center-redesign` z `main`.
- Commit `782f6dd75dd276baed312526f2442f04548c7f25`: przebudowa głównego okna w kierunku nowoczesnego, ciemnego panelu sterowania.
- `main.py`: odświeżono paletę i style kontrolek, wprowadzono lewą nawigację zakładek, nowy nagłówek CONTROL CENTER, hero panel z START SCAN / STOP / PODGLĄD EKRANU, cztery KPI (wykryte oferty, aktywne filtry, zapisane zakupy, grupy cen), podgląd pulpitu i LIVE ACTIVITY. Dodano aktualizację KPI po odświeżeniu tabel oraz czytelniejszy status OCR/siatki.
- `README.md` zaktualizowany w commicie `4d7c61672f9f3b4a97c6ef0f90d6776f47b2027f`, opisuje nowy układ GUI i aktualny przycisk START SCAN.
- Ta zmiana jest pierwszym etapem redesignu, nie pełnym zakończeniem wszystkich prac GUI. Należy sprawdzić build/testy, poprawić ewentualne regresje, a następnie dopracować poszczególne widoki: Item Registry/filtry, scanner, historia cen, konto/overlay i ustawienia. Warto rozdzielić dodawanie/edycję reguł od listy aktywnych BUYING/SELLING, jeśli można zachować kompatybilność istniejącego formatu settings.json.
- Po zakończeniu walidacji branch powinien trafić do PR, a nie być scalany bez sprawdzenia CI.

### Następne zadania — kontynuować całościowo
1. Zweryfikować Python Checks i Windows Build dla aktualnej gałęzi GUI; naprawić błędy przed PR.
2. Dokończyć UX panelu: czytelna nawigacja, responsywne układy, Item Registry, statusy BUYING/SELLING, edycja/duplikowanie/usuwanie filtrów, lepsza tabela ofert i historii, ustawienia suwaków Refresh Rate / Confirm Delay / Restart Delay / Action Delay, dopracowany overlay i walidacja pól.
3. Uzupełnić testy logiki filtrów i formatowania/aktualizacji KPI; nie dodawać atrap kontrolek, które nic nie robią.
4. Dokończyć odporność OCR, detekcji siatki, kart, tooltipów, nawigacji i zmiany stron. Testy syntetyczne nie zastępują walidacji na rzeczywistym rynku.
5. Bez screenshotów rzeczywistego UI nie zgadywać współrzędnych NPC, kart, potwierdzenia ani ekwipunku. Gdy dojdzie się do walidacji, potrzebny będzie eksport diagnostyczny z realnego rynku/tooltipa/ekwipunku.
6. Automatyczny zakup pozostaje wyłączony. Nie klikać zielonej wełny, dopóki dialog nie jest jednoznacznie i stabilnie rozpoznany wraz z zieloną kontrolką po lewej i czerwoną „Wróć” po prawej; potem wymagane są dwie klatki i weryfikacja otrzymanego itemu. Po zakupie nie otwierać rynku ponownie, dopóki nie ma wiarygodnego rozpoznania widocznego NPC/interakcji.
7. Dopiero po ukończeniu pełnego zakresu i wszystkich testów wykonać finalny Windows build. Artifacty PR i buildy kontrolne nie są wydaniem.

### Ważne ograniczenie ciągłości
Praca może być wykonywana tylko w aktywnej turze z dostępnymi narzędziami. Nie ma procesu działającego samodzielnie po zakończeniu odpowiedzi; nie obiecywać pracy w tle.

## Najnowszy zapis rozmowy
Pełny handoff sesji 29.12.2026 (scalenie PR #6, redesign GUI, żądanie użytkownika, ograniczenia i następne zadania): `SESSION_HANDOFF_2026-12-29.md`.

## Najnowszy stan — UX 29.12.2026
Branch `feature/market-workflow-ux-hardening` zawiera kolejne zmiany GUI: wyszukiwanie reguł i edycja po dwukliku, anulowanie formularza, poprawione duplikowanie reguł, wyszukiwarkę historii, eksport CSV, czyszczenie historii z potwierdzeniem, pełniejszą analizę wieku próbek, zarządzanie ręcznym rejestrem zakupów oraz przeciągany overlay z zapamiętywaniem pozycji. Szczegóły i ograniczenia są w `SESSION_HANDOFF_2026-12-29.md`. Czeka na CI; nie scalać przed sukcesem Python Checks i Windows Build. Nadal nie ma realnej walidacji na screenshotach Roblox ani automatycznego zakupu.

PR #8 dodatkowo dodaje `market_history.py` oraz testy CSV/search; oba workflow mają uwzględniać nowy moduł, a quick-start builda wskazuje START SCAN na Overview. Szczegóły w `SESSION_HANDOFF_2026-12-29.md`.

Settings w branch `feature/market-workflow-ux-hardening` mają też wersjonowany backup JSON z walidacją, świadome wykluczenie danych konta/zgody/ścieżki OCR/koordynatów monitora oraz przyciski cofnięcia zgody i resetu kalibracji. Testy: `tests/test_market_config.py`. Szczegóły w `SESSION_HANDOFF_2026-12-29.md`.

`build_exe.bat` również zaktualizowany: lokalny build wymaga ENG+POL Tesseract, uruchamia py_compile i wszystkie testy przed PyInstaller, dołącza Tesseract oraz START-HERE. Nie budować EXE, gdy testy nie przejdą.
Eksport ustawień wywołuje `save_all()` przed utworzeniem backupu, aby obejmował bieżące zmiany w GUI.


## Zapis postępu — 29.12.2026, automatyczny onboarding rynku

- PR #8 „Improve market workflow UI, history and overlay” został scalony do `main` po sukcesie Python Checks i Windows Build. Merge commit: `7015372a6c38e842dc33edbdcd52055113e14234`. Windows Build run `52548855851` zakończył się sukcesem; artifact kontrolny `KosaAutoMarket-Windows` ID `18155163545` istnieje, ale nie jest finalnym wydaniem.
- Utworzono branch `feature/automatic-market-onboarding-diagnostics`. Dodano `market_onboarding.py` i `tests/test_market_onboarding.py`.
- Nowa pełna diagnostyka: po zgodzie na ekran użytkownik otwiera rynek; aplikacja rozpoznaje rynek, automatycznie wykrywa siatkę 9×4, odczytuje karty i powoli najeżdża na maksymalnie cztery czytelne oferty. Tooltip jest sprawdzany względem nazwy i ceny karty.
- Item Registry i START są blokowane do czasu potwierdzenia minimum trzech tooltipów oraz wykrycia pola sprzedawcy przynajmniej raz. Profil zapisuje rozdzielczość, anchor-y, siatkę i zweryfikowane próbki. Zmiana rozdzielczości, reset siatki lub cofnięcie zgody unieważnia gotowość.
- Diagnostyka nie klika ofert ani przycisków zakupu. Automatyczny zakup nadal nie istnieje.
- Do walidacji na prawdziwym ekranie Roblox nadal potrzebny będzie raport diagnostyczny użytkownika. Obecny proces jest zaimplementowany, ale nie można twierdzić, że OCR i auto-grid działają niezawodnie na jego konkretnym UI bez takiego testu.
- Nowy moduł musi być objęty Python Checks i Windows Build; PyInstaller ma jawny hidden import.

- Uzupełnienie workflow: po starcie aplikacji zgoda na przechwytywanie ekranu jest pytana automatycznie; po zaakceptowaniu aplikacja sama rozpoczyna pełną diagnostykę rynku (bez konieczności klikania przycisku). Rynek powinien być otwarty przed uruchomieniem programu. Jeśli rynek nie jest widoczny lub diagnostyka nie przejdzie, można ją ponowić w zakładce Skaner rynku.


### Utwardzenie pewności OCR — 29.12.2026
- `market_onboarding.py` wymaga teraz średniej pewności Tesseract co najmniej 55% dla potwierdzenia tooltipa.
- `build_market_profile` ponownie sprawdza próg, więc ręcznie oznaczona jako verified próbka z niską pewnością nie odblokuje aplikacji.
- Dodano testy niskiej pewności dla próbki i profilu.
- README i handoffy poprawiono również pod kątem wcześniejszego błędnego zapisu sekwencji `\\n` jako tekstu zamiast prawdziwych nowych linii.


### Purchase authorization groundwork — 29.12.2026
- PR #9 (guided hover diagnostics) merged into main as `c677b0b6458e1d4863e6e504a47e791ec096e567`; its current-head Python Checks and Windows Build both succeeded. The resulting PR artifact was validation-only, not a final release.
- Added `market_purchase_flow.py`: a fail-closed, read-only authorization policy. It requires explicit auto-buy opt-in, exact expected item, matching card/tooltip price (1% tolerance), verified tooltip, seller identity, all configured filters, and two stable confirmation-dialog captures with green-left confirm/red-right back.
- Added `tests/test_market_purchase_flow.py` covering explicit opt-in, tooltip verification, seller, exact item/price, max-price rule, two-frame stability and reversed controls.
- Added the new module to Python compile checks and Windows PyInstaller hidden imports.
- Latest main HEAD: `7dffd1486d4b83ab01f38e33f90d068da3f67922`. Python Checks run `52557513679` and Windows Build run `52557513618` are running; do not call this head verified until both succeed.
- Important: this is authorization logic only. No code currently clicks the market listing or green confirm control, and no purchase is executed. Inventory verification exists as a tested read-only two-frame helper but is not wired into a transaction. NPC return automation is also not wired.
- Real market validation still needs a diagnostic screenshot from the user's Roblox session.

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


## Kontynuacja 29.12.2026 — automatyczny powrót NPC
- PR #11 „Add guided market resume after verified purchase” został scalony do main po sukcesie obu workflow. Merge commit: 80aebcc671f0e9a9f662931fdc48f34ed7696478; Python Checks run 52564593449 SUCCESS; Windows Build run 52564593419 SUCCESS. Artifact tego PR jest kontrolny, nie finalny release.
- Użytkownik potwierdził, że sam przeprowadzi testy na żywym Robloxie; ode mnie oczekuje dopracowania zakupu, automatycznego powrotu do NPC i finalnego EXE. Nie wysyłać pośrednich buildów.
- Branch feature/verified-npc-auto-return: dodano market_npc.py z walidacją zapisanego punktu NPC, mapowaniem kliknięcia na podglądzie do współrzędnych źródłowego obrazu, blokadą przy zmianie rozdzielczości/pochodzenia monitora i wymogiem dwóch pozytywnych odczytów rynku.
- Settings: checkbox automatycznego ponownego otwierania rynku (domyślnie OFF), wybór punktu NPC na screenshotcie normalnego widoku świata, status i usuwanie kalibracji.
- Po potwierdzeniu zakupu w dwóch klatkach ekwipunku użytkownik zamyka inventory i potwierdza. Aplikacja chowa własne okna, wykonuje maksymalnie jedno kliknięcie zapisanego punktu, czeka i wymaga rozpoznania rynku w dwóch kolejnych klatkach o identycznym rozmiarze i pochodzeniu. Jeśli ekran/monitor się zmieni lub OCR nie potwierdzi rynku, nie klika ponownie i nie uruchamia skanera.
- Jeśli rynek jest już otwarty, pomija kliknięcie NPC i przechodzi do walidacji dwóch klatek. Po sukcesie wznowienie skanera ponownie waliduje rynek/profil/siatkę; potwierdzenie auto-buy z początku sesji jest przenoszone wyłącznie do tego wewnętrznego wznowienia.
- To nie prowadzi postaci przez mapę ani nie obraca kamery; zakłada, że po zakupie postać nadal stoi przy NPC. Użytkownik musi wskazać prawidłowy punkt NPC ze screenshotu i zamknąć inventory przed kliknięciem. Live validation należy do użytkownika.
- Dodano tests/test_market_npc.py (5 testów) i włączono moduł do Python Checks, Windows Build, PyInstaller hidden imports oraz build_exe.bat.


### Dodatkowe utwardzenie auto-buy — 29.12.2026
- Przed otwarciem oferty program wykonuje dwa niezależne odczyty tooltipa. Oba muszą potwierdzać tę samą nazwę, cenę (tolerancja 1%) i sprzedawcę; oba wymagają realnego OCR confidence co najmniej 85%, rozpoznanego tooltipa i przejścia reguły.
- Bezpośrednio przed kliknięciem oferty program przechwytuje cały pulpit ponownie i wymaga tego samego desktop origin oraz rozpoznanego widoku rynku. Jeśli rynek/monitor się zmieni, skaner zatrzymuje się bez kliknięcia oferty.
- Punkt NPC jest kalibrowany po potwierdzeniu przez użytkownika, że rynek i ekwipunek są zamknięte, a NPC widoczny w zwykłym widoku świata.


## Purchase race guard — 29.12.2026
- Before clicking a listing, the app now re-reads all visible cards from a fresh full-desktop capture and compares the exact original slot against the current slot.
- The guard requires the same normalized full item name, price within one cent, and matching title color whenever the original color was known. Missing/ambiguous OCR or any mismatch stops the scan without clicking the listing or confirmation button.
- This closes a stale-coordinate race where a listing could be bought by another player or the market page could change while tooltip OCR was running.
- Added unit tests for same-slot success, changed item, changed price, changed title color, and unreadable cards. Live Roblox validation remains the user's task; auto-buy remains opt-in and OFF by default.

- Final card revalidation OCR reads only the candidate's one grid slot instead of all 36 cards, reducing the time between the last screenshot and the listing click while preserving fail-closed behavior.


## Roblox foreground focus guard — 29.12.2026
- Review po PR #13 wykazał, że helpery przechwytujące pulpit przywracały okno aplikacji przez `raise_()` i `activateWindow()`. Mogło to przejąć pierwszy plan z Roblox i sprawić, że kolejne ruchy/kliknięcia trafiały w okno aplikacji zamiast gry.
- Zmieniono przywracanie okien po capture: aplikacja odzyskuje widoczność, ale nie wymusza aktywacji ani przejęcia fokusu. Jawne STOP nadal przywraca okno aplikacji użytkownikowi.
- Zmiana obejmuje przechwytywanie pulpitu, wykrywanie kontrolek nawigacji, odczyt sygnatury strony oraz powrót NPC. Wymaga walidacji Actions i testu użytkownika na Robloxie.
