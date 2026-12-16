---
name: status
description: "Status prac nad zadaniem, do odesłania zgłaszającemu: klientowi, PM-owi, PO."
metadata:
  hermes:
    tags: [procedure]
---

# Status

Wiadomość zwrotna do osoby, która zadanie zgłosiła: klienta, PM-a, PO. Gotowa do
wklejenia w maila albo na czat, napisana tak, jakby autor pisał do kolegi z
zespołu, a nie jakby zdawał raport.

Odbiorca jest nietechniczny i nie czytał kodu. Dostaje **skutek**, nie drogę do
niego. Szczegóły autor dopisze, gdy ktoś o nie zapyta - wiadomość ma pytania
prowokować, nie uprzedzać.

Obok `report`, nie zamiast niego. `report` wychodzi od sesji, pyta o odbiorcę i
kształt, i zapisuje dokument. `status` wychodzi od **tekstu zgłoszenia**, ma
jeden kształt i oddaje czysty tekst do wklejenia.

## Zacznij od zgłoszenia

Pracuj na oryginalnym tekście: wklejonym mailu, cytacie ("Szymon pisał: ..."),
opisie błędu. Bierzesz z niego dwie rzeczy - czego zgłaszający oczekiwał i
jakimi słowami opisał objaw. Jego własne liczby, daty i nazwy wracają do
wiadomości; po nich pozna, że to o jego sprawie.

Gdy tekstu zgłoszenia nie ma, poproś o niego i zatrzymaj się. Status napisany z
samej historii zmian opisuje pracę autora, a nie problem zgłaszającego.

## Zakres: jeden wątek

Wiadomość dotyczy **wyłącznie** tych zadań, o które autor poprosił, wywołując
ten skill. Poza nią zostają statusy sąsiednich zgłoszeń, odkrycia zrobione po
drodze, ciekawostki wychodzące z danych i poprawki wrzucone przy okazji.

Fakt poboczny wchodzi tylko wtedy, gdy tłumaczy przyczynę, decyzję albo kształt
rozwiązania - wtedy na tych samych prawach co fakt główny, bez zapowiadania, że
jest poboczny.

Każdy fakt przechodzi jeden test: **czy zmienia to, co zgłaszający zobaczy albo
o czym zdecyduje?** Jeśli nie, zostaje u autora.

Fakt, który przeszedł, zachowaj **w całości**, a zapisz **ogólnie**: zgłaszający
ma wiedzieć, że liczyliśmy od złej daty, bez nazwy kolumny, z której ją
braliśmy. Komplet faktów, ogólny zapis - to jest cała trudność tej wiadomości.

## Kształt: stan przed, stan po, wymagania

Pierwsze zdanie nazywa, czego status dotyczy, i mówi, na czym sprawa stoi.
Opisowo, a jeśli zgłoszenie ma identyfikator albo źródło - razem z nim
("zadanie 2 z listy Tandemu", "błąd `P-4471`", "to, co Mietek zgłaszał w
Prospektorze").

Dalej dwa albo trzy akapity.

**Stan przed** - co było nie tak i co zgłaszający z tego miał. Tu pada
**przyczyna**, nie sam objaw: nie "data się nie zgadzała", tylko "liczyliśmy ją
od byle wizyty w serwisie". Gdy zgłoszenie było życzeniem, a nie usterką, w tym
miejscu stoją oczekiwania.

**Stan po** - co trzeba było zrobić i jak to wygląda teraz. Mechanizm poprawki
opisany do końca, razem z przypadkami brzegowymi. To jedyne miejsce, gdzie
szczegółowość jest zaletą: z niego zgłaszający zrozumie, czy jego problem
naprawdę zniknął.

**Wymagania**, gdy są - czego brakuje z zewnątrz, na co czekamy i co się stanie,
gdy to dostaniemy. Jako prośba do konkretnej osoby albo firmy, nie jako lista
braków.

## Rejestr

Pierwsza osoba. Liczba mnoga tam, gdzie mówisz o pracy zespołu ("liczyliśmy",
"zmieniliśmy", "potrzebujemy"), pojedyncza tam, gdzie mówisz od siebie ("wiem,
że są harmonogramy takich przeglądów"). Tryb oznajmujący - piszesz o tym, co
jest.

Słownictwo z rozmowy przy kawie: "system brał", "auto pokazuje", "to zależy od
modelu i silnika". Nazwy tabel, funkcji, migracji i plików zostają u autora.

Język zgłaszającego - po polsku, jeśli pisał po polsku.

## Zapis wiadomości

Czysty tekst, akapity oddzielone pustą linią. Akapit zaczyna się zdaniem albo
krótkim wprowadzeniem zakończonym dwukropkiem ("Co było nie tak:", "Czego
potrzebujemy od Tandemu:"), po którym tekst płynie dalej w tej samej linii.

Myślnik to `-`. Cudzysłów to `"`. Dopowiedzenie idzie po `-` albo w nawiasie.
Identyfikatory i kody obejmij backtickami i na tym kończy się całe formatowanie.

## Jak to brzmi

Fragment gotowej wiadomości, do kalibracji rejestru - nie szablon do wypełnienia:

```
Punkt 2 z listy Tandemu jest zrobiony i od teraz działa.

Co było nie tak: system liczył datę następnego przeglądu od ostatniej wizyty w
serwisie - jakiejkolwiek. Wymiana opon czy dolanie płynu przesuwały "następny
przegląd" o rok dokładnie tak samo jak prawdziwy przegląd. A jeśli auto nie było
jeszcze na żadnym przeglądzie, braliśmy datę faktury. Stąd te 02.12 zamiast
11.12 w aucie ze zgłoszenia - między fakturą a rejestracją było dziewięć dni.

Jak to teraz wygląda: data liczy się od autentycznie ostatniego przeglądu, a
jeśli auto nigdy na przeglądzie nie było - od daty pierwszej rejestracji, albo
nawet od daty wystawienia faktury, gdy nie mamy daty rejestracji. Auto ze
zgłoszenia pokazuje już 11.12, czyli to, czego oczekiwał doradca.

Czego potrzebujemy jeszcze od Tandemu: druga część zgłoszenia - "albo przebieg"
- jest gotowa, ale wyłączona. Brakuje jednej informacji: co ile kilometrów
liczą przegląd. Zależy to od modelu i silnika, poza tym wiem, że są harmonogramy
takich przeglądów dla nowych aut, a nie chcemy zgadywać, bo pomyłka przesunie
terminy całej flocie. Jak podadzą liczbę albo harmonogram, włączamy jednym
wpisem, bez kolejnego wdrożenia.
```

## Zanim oddasz tekst

Pierwsze zdanie statusu jest **twierdzeniem o ukończeniu** i wiąże je `verify`:
"zrobione" i "działa" idą do klienta tylko z dowodem z tej sesji. Bez niego
napisz stan, który masz naprawdę.

Potem przeczytaj tekst i potwierdź, że:

- pierwsze zdanie mówi, o czym jest wiadomość i czy rzecz jest zrobiona;
- stan przed nazywa przyczynę, nie sam objaw;
- każdy fakt przeszedł test "zobaczy albo zdecyduje";
- nazwy plików, funkcji i numery migracji zostały u autora;
- całe formatowanie to akapity i backticki wokół identyfikatorów.

Oddaj tekst w odpowiedzi, gotowy do skopiowania. Zapisuj go do pliku tylko wtedy,
gdy autor o to poprosi.
