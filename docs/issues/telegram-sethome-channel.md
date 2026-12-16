# Telegram: ustawić sethome Channel

Status: done
Type: enhancement
Blocked by: none

Dla profilu Telegram należy ustawić Channel na `sethome`.

## Co to okazało się znaczyć

`/sethome` to komenda gatewaya uruchamiana **w samym czacie**: ustawia ten czat jako
`home_channel` platformy, czyli miejsce, do którego trafia wszystko wysyłane bez podanego
id — joby crona i powiadomienia gatewaya. Bez tego nie mają dokąd pójść i milkną
(`gateway/run_startup.py`: *"no home channel configured for telegram; run /sethome on the
desired chat first"*).

Czyli zgłoszenie nie było o nazwie kanału, tylko o tym, że kanał domowy jest nieustawiony.

## Dlaczego nie przez `/sethome`

`/sethome` woła `persist_home_channel` → `save_config`, a zapis `config.yaml` przez Hermesa
podmienia symlink tego repo na zwykły plik (`AGENTS.md`, „Hermes writes `config.yaml` too").
Kanał domowy by działał, a każda późniejsza zmiana w tym repo nie robiłaby nic — po cichu.
Dlatego blok jest wpisany ręcznie w `profile/config.yaml`.

## Co zostało zrobione

- `profile/config.yaml`, `platforms.telegram.home_channel`: `platform`, `chat_id`,
  `user_id`, `name: "DM"`. Celem jest rozmowa prywatna z botem — w DM `chat_id` równa się
  `user_id`, i tak samo ustawia to własny kreator Hermesa
  (`hermes_cli/setup_platforms.py`: `save_env_value("TELEGRAM_HOME_CHANNEL", first_user_id)`).
- `chat_id` i `user_id` są zapisane jako `${TELEGRAM_HOME_CHANNEL}`, nie jako liczba:
  `gateway/config_loader.py` rozwija `${VAR}` po całym configu, zanim zbuduje
  `GatewayConfig`, więc id zostaje w gitignorowanym `.env` o prawach 600 — razem z tokenem
  i allowlistą — zamiast wejść do gita.
- `$HERMES_HOME/.env`: `TELEGRAM_HOME_CHANNEL` ustawione na id z `TELEGRAM_ALLOWED_USERS`.
  Cron czyta tę zmienną wprost i dopiero potem sięga do configu
  (`cron/scheduler_delivery.py`), więc obie drogi dostarczania są pokryte z dwóch stron.
- `scripts/check.py`: ref, którego zmiennej nie ma w `.env`, jest teraz FAIL-em. Niepodstawiony
  `${...}` jest gorszy niż brak kanału — `_home_chat_id` zwraca wtedy literał jako `chat_id`
  i wysyłka wywala się dopiero na Telegramie, zamiast powiedzieć, że domu nie ma.

## Weryfikacja

Na ścieżce, której naprawdę używa gateway (`read_yaml_layers` → `GatewayConfig`):
`name='DM'`, `user_id` ustawione, `thread_id=None`, a `chat_id` to rozwinięte 10-cyfrowe id
zgodne z allowlistą. `make check` przechodzi (`config.yaml's ${TELEGRAM_HOME_CHANNEL} has a
value in .env`), `make test` 297/1. Nie wysłano żadnej wiadomości na Telegram — potwierdzenie
końcowe to jeden `hermes send telegram "…"` albo pierwszy job crona.

## Gdyby kanałem miała być grupa

Wtedy `chat_id` jest ujemny i inny niż `user_id`, a dla grupy z tematami dochodzi
`thread_id` — wypełnia je poprawnie tylko `/sethome` uruchomione w docelowym wątku. Po takim
`/sethome` trzeba przenieść blok z odłączonego `config.yaml` z powrotem do
`profile/config.yaml` i zrobić `make install`, żeby odtworzyć symlink. Dla crona w trybie
tematów jest osobna gałka: `TELEGRAM_CRON_THREAD_ID` bije `TELEGRAM_HOME_CHANNEL_THREAD_ID`,
bo dostawa do korzenia DM-u ląduje w lobby, w którym nie da się odpowiedzieć.

## Comments

- 2026-12-15: notatka dodana na prośbę Pawła; kontekst do ustalenia przy triage.
- 2026-12-16: triage i wykonanie. Cel: DM z botem (wybór Pawła). Kanał ustawiony przez repo,
  nie przez `/sethome`, żeby nie odłączyć `config.yaml`.
