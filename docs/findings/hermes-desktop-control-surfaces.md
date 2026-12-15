---
title: Sterowanie Hermes Desktop ze skryptu
type: finding
status: confirmed
updated: 2026-12-15
tags: [desktop, gateway, rpc, automation, voice, approvals]
---

# Sterowanie Hermes Desktop ze skryptu

Pytanie: czy da się napisać `hermesctl`, który przełącza czaty, scrolluje transkrypt,
dyktuje i akceptuje/odrzuca zapytania o zgodę.

Odpowiedź w jednym zdaniu: **nie ma jednego API do okna** — są trzy rozłączne powierzchnie
(RPC bramki, deep link, klawiatura), każda zabiera część tej listy, a scroll zostaje tylko
dla klawiatury.

Wszystkie ustalenia pochodzą z przypiętego checkoutu
`~/.local/share/trismegistos/hermes` (rev z `hermes.rev`,
`7bd5e4f251442d0d9040c06a2e5e65f822672c46`) i z żywej bramki tego profilu.

## 1. RPC bramki — jedyne prawdziwe API

Desktop nie jest aplikacją, do której się mówi; jest **klientem** bramki, dokładnie tak samo
jak TUI. Bramka serwuje JSON-RPC po WebSocket i każdy proces, który zdobędzie bilet, jest
równorzędnym klientem.

Wejście jest udokumentowaną komendą:

```
$ trismegistos gateway attach --json
{"url":"ws://127.0.0.1:43275/api/ws","ticket":"gPEvc1yx…","protocols":["hermes-gateway-v1","hermes-gateway-ticket.gPEvc1yx…"],"state":"ready",…}
```

Bilet jest jednorazowy i wygasa po 30 s (`hermes gateway attach --help`). Dialuje się
`url` z obydwoma subprotokołami i mówi ramkami `{"jsonrpc":"2.0","id":N,"method":…,"params":…}`
(`hermes_cli/gateway_connection.py:510`, `tui_gateway/server.py:752`).

Sprawdzone na żywo na tym profilu (`ping` → `{"pong": true}`, `session.list` → lista czatów z
`session_id`), więc to nie jest wniosek z lektury kodu, tylko działające wywołanie.

Metody rejestruje `tui_gateway/*.py` dekoratorem `@method(...)`; z listy ~150 istotne są:

| Akcja | Metoda |
|---|---|
| lista / otwarcie / utworzenie / zamknięcie czatu | `session.list`, `session.resume`, `session.create`, `session.close`, `session.most_recent` |
| wysłanie tury, sterowanie nią | `prompt.submit`, `prompt.background`, `prompt.btw`, `session.interrupt` |
| czytanie transkryptu (również wstecz) | `session.events.since`, `session.events.stats` |
| **zgody: akceptuj / odrzuć** | `approval.pending`, `approval.respond`, `clarify.respond` |
| komendy slash | `command.dispatch`, `slash.exec` |
| **dyktowanie** | `voice.toggle` (`on`/`off`/`tts`/`status`), `voice.record` (`start`/`stop`), `voice.tts` |
| tytuł, archiwizacja, kompresja, branch | `session.title`, `session.archive`, `session.compress`, `session.branch_stored` |

Dwa zastrzeżenia, które decydują o kształcie skryptu:

- **`approval.respond` bierze dokładnie cztery klucze** i nic poza nimi:
  `{session_id, execution_generation, prompt_id, choice}` — inny zestaw to `invalid_params`
  (4001), co jest sprawdzone (`gateway/session_controls.py:1153`). `prompt_id` to
  `request_id` z kolejki bramki (`session_pending_controls.py:21`), a `execution_generation`
  to generacja tury — oba przychodzą w polu `prompts` odpowiedzi na `session.resume`
  (`session_controls.py:868`). Dlatego odpowiadanie to zawsze **resume-then-respond na jednym
  gnieździe**. Forma z samym `request_id` to wire sprzed Desktopa 0.23 i jest tłumaczona tylko
  dla gniazd, które już się nią odezwały (`hermes_cli/web_server_session_relay_prompts.py`).
- **`voice.record` nagrywa po stronie backendu**, nie w oknie: capture i transkrypcja idą przez
  `hermes_cli.voice`, a wynikowy event `voice.transcript` wraca **do transportu, który zawołał**
  (`tui_gateway/methods_voice.py:38-42`, `:752`). Czyli skrypt dostanie tekst do siebie, a nie
  do composera w oknie — dyktowanie „do okna" to nadal klawiatura (punkt 3). Na tym pudełku ta
  ścieżka i tak jest martwa: `voice.toggle status` mówi
  `Audio capture: MISSING (PortAudio system library not found)`. Okno nie jest tym dotknięte,
  bo mikrofon bierze z renderera (`use-mic-recorder.ts`), nie z backendu.
- **`prompt.submit` wymaga subskrypcji i klucza idempotencji**: `session.resume` najpierw,
  potem `{session_id, text, submission_id}` — bez `submission_id` authority odrzuca
  (`session_controls.py:1023`).

Precedensy, że tą drogą da się zrobić pełnego klienta: `hermes_cli/gateway_chat_commands.py`
(klasyczny CLI mapuje `/approve` na `approval.respond`, `/title` na `session.mutate rename`)
i `acp_adapter/gateway_server.py:1222`.

## 2. Deep link — przełączanie czatu w otwartym oknie

Trasa czatu w rendererze to po prostu `/<session_id>`
(`apps/desktop/src/app/routes.ts:20,212` — „the route is the source of truth for which chat is
on screen"), a `hermes://open/<path>` jest tłumaczone na tę trasę
(`src/lib/hermes-open-target.ts:163`). Czyli:

```
hermes://open/20261211_215709_e05a6896
hermes://open/local-042434b53d1779f1bbc55177d8fae5026993cb6002586ac3a26f96bb970dcc55
```

przełącza **to konkretne okno** na ten czat. Id-ki sesji są bezpieczne dla ścieżki
(`isSafeAppPath` odrzuca `:`, `..`, `\`).

Co jeszcze przyjmuje deep link (`src/lib/deeplink-routes.ts`): `hermes://blueprint/<name>?slot=v`
— wstawia gotową komendę `/blueprint` do composera (nie wysyła), `mcp/install`,
`plugin/install`, `skill/install` (każdy z jawnym potwierdzeniem w UI),
`hermes://close-preview` (awaryjne wyjście z fullscreenowego preview).
`chat` jest zarezerwowane, ale **nie ma handlera** — `hermes://chat/<id>` nic nie robi.

Dostarczenie linku do działającej aplikacji na Linuksie: **argv drugiego uruchomienia**.
Primary ma single-instance lock i wyciąga URL z argv w `second-instance`
(`electron/main.ts:16848,16867`, `electron/main-window-lifecycle.ts:68`; test
`main-window-lifecycle.test.ts:212` przepuszcza `['Hermes','hermes://session/abc','--close-preview']`).
Dokładnie tak działa `hermes desktop --close-preview` (`hermes_cli/main_desktop.py:1849`) — gotowy
wzorzec dla `hermesctl`.

**Czego brakuje na tym pudełku:** `xdg-settings get default-url-scheme-handler hermes` jest puste,
a wpis, który Hermes sobie instaluje (`~/.local/share/applications/com.nousresearch.hermes.desktop`)
ma `Exec=/home/placek/.local/bin/hermes desktop --skip-build` — czyli ścieżkę, która na NixOS nie
wstaje (dlatego istnieje `menu/trismegistos.desktop.in`). `trismegistos.desktop` nie ma linii
`MimeType=x-scheme-handler/hermes`. Wniosek: `xdg-open hermes://…` nie zadziała, dopóki nie
dopiszemy MimeType do naszego wpisu i nie ustawimy handlera — albo dopóki `hermesctl` nie odpali
spakowanego binarium wprost, z `LD_LIBRARY_PATH` z wrappera.

## 3. Klawiatura — scroll i wszystko, co jest tylko w rendererze

Renderer nie wystawia niczego na zewnątrz. Port CDP jest **twardo zamknięty w spakowanym
buildzie** — `isPackaged` wygrywa z każdą zmienną środowiskową
(`electron/dev-cdp.ts`: „Packaged wins over everything"); 9222 otwiera się wyłącznie przy
`HERMES_DESKTOP_DEV_SERVER`. Playwright z `apps/desktop/e2e` to druga droga, ale to osobny,
testowy launch aplikacji.

Zostaje wstrzykiwanie klawiszy (Hyprland: `wtype` / `ydotool` / `hyprctl dispatch sendshortcut`,
okno `StartupWMClass=com.nousresearch.hermes`). Domyślne skróty z
`apps/desktop/src/lib/keybinds/actions.ts`:

| Akcja | Skrót |
|---|---|
| scroll transkryptu | `conversation.scrollPageUp` / `…PageDown` → `PageUp` / `PageDown` (:233) |
| następny / poprzedni czat | `session.next` / `session.prev` → `Ctrl+Tab`, `Ctrl+PageDown` / `Ctrl+Shift+Tab`, `Ctrl+PageUp` (:227) |
| nowy czat / karta / okno | `Alt+N` / `Alt+T` / `Alt+Shift+N` (:222) |
| **dyktowanie** | `composer.dictate` → `Ctrl+Shift+D` (:192) |
| tryb głosowy | `composer.voice` → `Ctrl+Alt+V` (:189) |
| **akceptuj / odrzuć zgodę** | `Enter` / `Escape` na aktywnej karcie zgody (`src/lib/keybinds/approval-keys.ts`) |
| paleta komend | `Ctrl+K`, `Ctrl+P` |

To jedyna droga do dyktowania, które ląduje w composerze okna, i jedyna do scrolla.

## 4. Czwarta droga, gdyby trzy nie starczyły

Wtyczka desktopowa ma pełny dostęp do renderera: `host.navigate(path)`, `host.composer`,
`openSession`, nasłuch eventów bramki (`apps/desktop/src/sdk/index.ts:501`). Wtyczka, która
otwiera lokalny socket i tłumaczy komendy na wywołania SDK, dałaby `hermesctl` scroll i
dyktowanie bez wstrzykiwania klawiszy — kosztem utrzymywania wtyczki przy wersjach Desktopu.

## 5. Co z tego stoi: `hermesctl`

`bin/hermesctl.in` -> `~/.local/bin/hermesctl` (`make hermesctl`, i jest w `make install`).
Jedno narzędzie nad trzema powierzchniami; wybór powierzchni jest per komenda, nie per
narzędzie:

```
hermesctl chats                 # session.active_list
hermesctl open '#2'             # deep link -> okno przeskakuje na ten czat
hermesctl next | prev           # Ctrl+Tab / Ctrl+Shift+Tab
hermesctl scroll up -n 3        # PageUp x3
hermesctl dictate               # Ctrl+Shift+D (start/stop)
hermesctl send-input            # wyslij to, co juz jest w inpucie czatu
hermesctl discard-input         # wyczysc input czatu
hermesctl pending               # co czeka na zgodę
hermesctl approve [--choice once|session|always] [--all] [--session ID] [--request ID]
hermesctl deny
hermesctl send "tekst" [--session ID]
hermesctl voice status          # backendowy tryb głosowy (NIE dyktowanie okna)
hermesctl rpc <method> k=v…     # reszta powierzchni
```

Zmierzone na żywym profilu 2026-12-15, nie wywnioskowane:

- **dyktowanie** — `hermesctl dictate` otwiera mikrofon: w `pw-dump` pojawia się strumień
  `Stream/Input/Audio` „PipeWire ALSA [Hermes]" w stanie `running`, a drugie wywołanie go
  zamyka. Okno było przy tym **nieaktywne** (fokus miał Slack), więc keybind działa w tle.
- **akceptuj / odrzuć** — przy `approvals.mode: manual` (przełączonym na czas testu i
  przywróconym co do bajtu) `hermesctl pending` pokazał prompt
  `rm -rf /tmp/hermesctl-probe`, `hermesctl deny` go rozwiązał, a agent dostał
  `BLOCKED: Command denied by user`; drugi przebieg z `approve` dał
  `Command required approval (delete in root path) and was approved by the user`.
  **Uwaga o smart mode:** przy domyślnym `approvals.mode: smart` prompt w ogóle nie dochodzi
  do człowieka — bramka oznaczyła `rm -rf` jako „delete in root path" i **auto-zatwierdziła**.
  Czyli `approve`/`deny` są potrzebne dokładnie tam, gdzie smart odmawia samodzielnej decyzji.
- **przełączanie czatu** — `hermesctl open '#2'` zostawia w `logs/desktop.log`
  `[deeplink] delivered open/local-0424…` + `[second-instance] relaunch (deepLink=yes)`.
- **scroll / next / prev** — `hyprctl` odpowiada `ok`; osobno potwierdzone, że syntetyczny
  skrót naprawdę dociera do okna (`CTRL SHIFT,0` = `profile.toggleAll` przestawił
  `hermes.desktop.showAllProfiles` w `ui-preferences.json`, z rewizją 20 -> 21 -> 22).
- **`send-input` / `discard-input`** — tekst wsiany w composer (`xyz`, znak po znaku przez
  type-to-focus), potem `discard-input`, potem `send-input`: do czatu **nic nie poszło**.
  Kontrola pozytywna w tym samym przebiegu: `abc` + `send-input` i wiadomość `abc` jest w
  transkrypcie. Obie akcje prowadzi `Ctrl+L` (`composer.focus` jako held key) — a nie miękkie
  klawisze fokusu `/` i `Enter`, bo pierwszy dopisuje znak do draftu, a drugi wysyła go, gdy
  composer już miał fokus. Czyszczenie to natywna edycja Chromium (select-all + Backspace) w
  contenteditable composera: **nie ma akcji `composer.clear`** do podpięcia, a `Escape` to
  `composer.cancel`, które zamyka popover i **przerywa trwającą turę**.

Czego `hermesctl` nie umie i nie uda: odczytać pozycji scrolla ani tego, który czat jest
na ekranie. Trasa jest źródłem prawdy dla okna, ale nie ma jej czym przeczytać z zewnątrz —
`next`/`prev`/`scroll` są z definicji ślepe.

To nie jest teoretyczne: pierwszy przebieg testu `send-input` wysłał `test` nie tam, gdzie
celowałem, bo okno w międzyczasie przeszło na inny czat (ślad został w
`preparedSubmissions.spent.v2` w localStorage, z id tamtej sesji). **Każda komenda klawiszowa
działa na czacie, który jest NA EKRANIE** — więc deterministycznie jest tylko
`hermesctl open <id>` najpierw, a potem reszta.

## Werdykt per akcja

| Akcja | Jak | Stan |
|---|---|---|
| przełączanie czatów (w oknie) | `hermes://open/<session_id>` przez argv drugiego uruchomienia | zmierzone |
| przełączanie czatów w kolejności | `Ctrl+Tab` / `Ctrl+Shift+Tab` | działa, ślepo |
| scroll w czacie | `PageUp`/`PageDown` przez `hyprctl sendshortcut` | działa, ślepo |
| dyktowanie (do composera okna) | `Ctrl+Shift+D` | zmierzone (strumień mikrofonu) |
| wyslanie tego, co jest w inpucie | `Ctrl+L` + `Enter` | zmierzone |
| wyczyszczenie inputu | `Ctrl+L` + `Ctrl+A` + `BackSpace` | zmierzone |
| dyktowanie (do skryptu) | `voice.toggle` + `voice.record` | wire jest, ale backend nie ma PortAudio |
| akceptuj / odrzuć | `approval.pending` -> `session.resume` -> `approval.respond` | zmierzone, obie strony |
| wysłanie wiadomości | `session.resume` -> `prompt.submit` | zmierzone |
| czytanie transkryptu | `session.resume` (`messages`) / `session.events.since` | działa |
| odczyt stanu UI (scroll, aktywny czat) | — | nie ma czym |

Nie ma ani jednego `hermesctl` w upstreamie — ale wszystko poza odczytem stanu UI stoi na
biletowanym RPC i dwóch dobrze udokumentowanych szczelinach, a nie na automatyzacji GUI.
