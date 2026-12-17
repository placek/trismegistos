---
name: journal
description: "Notatka do dziennika diurnus: krótka lista zadań dopisana do BACKLOG-u, po potwierdzeniu treści."
metadata:
  hermes:
    tags: [procedure]
---

# Journal

Zapisanie czegoś w dzienniku Pawła - zwykle kilku zadań, powiedzianych w jednym
zdaniu. Dziennik to osobne repozytorium w formacie `[x]it`; `diurnus_note`
dopisuje do jego BACKLOG-u, commituje i pushuje, więc wpis jest w telefonie
minutę później.

Odpala się na prośbę autora ("zapisz to", "dopisz do zadań", "zanotuj"), nigdy z
własnej inicjatywy.

Ten skill istnieje, bo zapis do cudzego dziennika ma jedną właściwość, której nie
ma żaden inny zapis w tym repo: **nie da się go zrecenzować**. Nie ma diffa do
przeczytania ani testu do odpalenia - jest tylko to, co autor powiedział, i to,
co zrozumiałeś. Stąd cała procedura niżej sprowadza się do jednego: pokazać
wpisy, zanim pojadą.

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

## Zapis

Jedno wywołanie na całą listę:

```
diurnus_note(items=["Kupić baterie do wagi", "Oddzwonić do przychodni"],
             kind="task",          # albo "note", gdy to nie jest rzecz do zrobienia
             category="zakupy")    # pomiń, gdy kategorii nie było
```

Pozycje różnych rodzajów idą **osobnymi wywołaniami**: `kind` dotyczy całej listy.

Narzędzie samo pullu­je przed zapisem, sprawdza, czy wpis parsuje się w formacie
aplikacji, i wycofuje zapis, gdyby miał popsuć plik - aplikacja odrzuca cały plik
za jedną złą linię, a ten sam plik karmi import kalendarza. Nie obchodź tego
`terminal()`-em: dziennik nie jest zamontowany w żadnym kontenerze, a te trzy
narzędzia to jedyne wejście.

## Co mówisz autorowi

To, co zwróciło narzędzie, a nie to, czego się spodziewasz. Odpowiedź niesie
`spoken_confirmation` i trzy osobne stany, bo znaczą trzy różne rzeczy:
zapisane i wysłane (jest w telefonie), zapisane i niewysłane (jest w repo, nie w
telefonie), niezacommitowane (nie ma go nigdzie, a następny pull się o to
wywali). `verify` wiąże tu tak samo jak wszędzie: "zapisane" bez odpowiedzi
narzędzia to twierdzenie bez dowodu.

Gdy `diurnus_note` nie ma w tej sesji - bo profil czyta dziennik tylko do odczytu
(tak jest u robota) - powiedz to wprost i oddaj listę w odpowiedzi, żeby autor
mógł ją zapisać sam. Lista ułożona i niezapisana jest nadal warta pokazania;
cicha porażka nie jest.
