---
name: journal
description: "Notatka do dziennika diurnus: krótka lista zadań zlecona kartą profilowi diurnus."
metadata:
  hermes:
    tags: [procedure]
---

# Journal

Zapisanie czegoś w dzienniku Pawła - zwykle kilku zadań, powiedzianych w jednym
zdaniu. Dziennik to osobne repozytorium w formacie `[x]it`, a dostęp do niego ma
**wyłącznie profil `diurnus`**: jego trzy narzędzia działają host-side i żaden
inny profil ich nie widzi ani nie dosięgnie plików. Dlatego ten skill niczego nie
zapisuje sam - **zleca to kartą**.

Odpala się na prośbę autora ("zapisz to", "dopisz do zadań", "zanotuj"), nigdy z
własnej inicjatywy.

## Co powstaje

Wpisy w **BACKLOG-u**, po jednej linii każdy, bez daty i bez godziny. Backlog to
lista rzeczy, które nie są na dziś; termin i miejsce w siatce dnia wybiera się w
aplikacji, bo tylko ona odmówi kolizji.

Tego nie zrobisz tą drogą i nie obiecuj tego: odhaczenia zadania, zmiany lub
usunięcia istniejącego wpisu, dopisania czegoś do dzisiejszego dnia, nadania
godziny. Poproszony o którąkolwiek z tych rzeczy, powiedz wprost, że umiesz
dopisać do backlogu, i zatrzymaj się.

## Jak układasz wpisy

Z tego, co autor powiedział, robisz listę krótkich pozycji - tak, jak zapisałby
je sobie sam:

- **Czasownik na początku, jedna rzecz na pozycję.** "Kupić baterie do wagi",
  "Oddzwonić do przychodni". "Załatwić sprawy" nie jest pozycją.
- **Jego słowa, nie twoje.** Nazwy, liczby i skróty zostawiasz takie, jakie padły
  ("NIU", "PLAY", "u mamy"). Niczego nie tłumaczysz na ładniejsze.
- **Nic, czego nie powiedział.** Brakujący szczegół nie jest do zgadnięcia: wpis
  ma być tym, co zostało powiedziane, bo to jego lista, a nie twoja
  interpretacja.
- **Kategoria tylko wtedy, gdy padła** albo wynika wprost ("zakupy", "rodzina").
  Zła kategoria jest gorsza niż żadna - profil `diurnus` sprawdzi nazwę po swojej
  tabeli i odmówi, gdy jej nie zna.
- **`note` zamiast `task`** tylko wtedy, gdy to nie jest rzecz do zrobienia, lecz
  coś do zapamiętania.

Pozycja ma najwyżej 280 znaków, a jedno zlecenie - najwyżej 12 pozycji. Dłuższa
lista to znak, że to już nie notatka: podziel ją albo zapytaj.

## Potwierdź, zanim zlecisz

Pokaż listę autorowi dokładnie w tej postaci, w jakiej pojedzie, i poczekaj na
"tak". To jedyny moment, w którym widać przesłyszenie albo twoją nadinterpretację
- potem wpis jest już commitem w jego repozytorium.

Przy jednej, oczywistej pozycji powtórzenie jej w zdaniu potwierdzającym
wystarcza za listę.

## Zlecenie

Karta na tablicy **`personal`**, przypisana profilowi **`diurnus`**:

```
kanban_create(
  board="personal",
  assignee="diurnus",
  title="dziennik: <ile> pozycji",        # albo sama treść, gdy jest jedna
  body=<treść poniżej>,
)
```

Treść karty ma jeden kształt, bo po drugiej stronie wystarczy ją przepisać w
wywołanie `diurnus_note` - nie opisuj zadania prozą:

```
Dopisz do backlogu dziennika:

kind: task
category: zakupy        # pomiń tę linię, gdy kategorii nie było

- Kupić baterie do wagi
- Oddzwonić do przychodni

Zrób to jednym wywołaniem diurnus_note i zamknij kartę tym, co zwróciło
`spoken_confirmation`.
```

Pozycje różnych rodzajów (`task` i `note`) idą **osobnymi kartami**, bo `kind`
dotyczy całego wywołania.

## Co mówisz autorowi

Oddajesz numer karty i mówisz, co się stanie: wpisy trafią do dziennika, gdy
dispatcher podejmie kartę - zwykle w ciągu minuty - a wynik wróci komentarzem.

**Nie pisz, że zapisane.** Do czasu zamknięcia karty nic nie jest w dzienniku, a
`verify` wiąże tu tak samo jak wszędzie: "zrobione" wymaga dowodu z tej sesji, a
dowodem jest dopiero komentarz workera. Jeśli autor chce potwierdzenia od razu,
powiedz, że możesz sprawdzić kartę za chwilę (`kanban_show`), i zrób to, gdy
poprosi.

Gdy karty nie udało się założyć - nie ma tablicy `personal`, nie ma narzędzi
kanbanowych w tej sesji - powiedz to wprost i oddaj listę w odpowiedzi, żeby
autor mógł ją wkleić sam. Lista ułożona i niezlecona jest nadal warta pokazania;
cicha porażka nie jest.
