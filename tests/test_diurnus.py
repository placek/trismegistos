"""The journal's format, read and written by this stack rather than by the app.

Every expected value here is a line taken from the real journal or from the app's own
specification (`.diurnus-app/src/lib/xit/line.ts`), never a string this parser produced — a
round-trip test whose fixture came out of the thing under test can only ever agree with
itself.

No git, no network, no Hermes: `journal.py` is given a directory and nothing else.
"""
import pytest

from diurnus import config, journal

#: The category table, as `.diurnus.toml` declares it. `kpitech` is a project, which is what
#: makes it a GROUP TITLE in the backlog rather than a tag on each line.
SETTINGS = """
format = "xit"

[[categories]]
tag = "rodzina"
name = "Rodzina"

[[categories]]
tag = "zakupy"
name = "Zakupy"
parent = "rodzina"

[[categories]]
tag = "sila"
name = "Siła"

[[categories]]
tag = "modlitwa"
name = "Modlitwa"

[[categories]]
tag = "kpitech"
name = "KPITech"
project = true
"""


@pytest.fixture
def repo(tmp_path):
    (tmp_path / config.SETTINGS).write_text(SETTINGS, encoding="utf-8")
    (tmp_path / ".git").mkdir()
    return tmp_path


@pytest.fixture
def cats(repo):
    return journal.categories(repo)


def is_cat(cats):
    return lambda slug: slug in cats


class TestReadingALine:
    """`parse_head`. Members stand at the end and are read from the end; what is left is text."""

    def test_a_recurring_backlog_line_gives_up_its_date_rule_and_id(self, cats):
        line, problem = journal.parse_head(
            '[ ] PLAY -> 2027-01-05 #repeat="FREQ=MONTHLY;BYMONTHDAY=5" #id=ttoqptmugyij7e',
            is_cat(cats))
        assert problem is None
        assert line == {"marker": "open", "text": "PLAY", "date": "2027-01-05",
                        "repeat": "FREQ=MONTHLY;BYMONTHDAY=5", "id": "ttoqptmugyij7e"}

    def test_an_hour_is_a_quarter_of_an_hour_and_comes_back_as_one(self, cats):
        line, _ = journal.parse_head("[x] Matutinum -> 2026-12-17T06:00 #modlitwa", is_cat(cats))
        assert (line["marker"], line["time"], line["date"]) == ("done", "06:00", "2026-12-17")
        assert (line["text"], line["tag"]) == ("Matutinum", "modlitwa")

    def test_an_unknown_tag_at_the_end_blocks_everything_behind_it(self, cats):
        """Faithful to the app, and surprising enough to pin: the loop reads members from the
        END and stops at the first word that is not one (`parseHead`, the `else break`). So a
        tag this journal does not declare leaves the date in the text rather than being
        skipped over — which is why `categories()` is load-bearing rather than cosmetic."""
        line, _ = journal.parse_head("[x] Matutinum -> 2026-12-17T06:00 #niemaTakiej",
                                     is_cat(cats))
        assert line["text"] == "Matutinum -> 2026-12-17T06:00 #niemaTakiej"
        assert "date" not in line and "time" not in line

    def test_a_tag_that_is_a_category_leaves_the_text(self, cats):
        line, _ = journal.parse_head("[ ] Kupić baterie #zakupy", is_cat(cats))
        assert (line["text"], line["tag"]) == ("Kupić baterie", "zakupy")

    def test_an_item_can_be_nothing_but_a_time_and_a_category(self, cats):
        line, _ = journal.parse_head("[ ] -> 2026-12-17T13:00 #sila", is_cat(cats))
        assert (line["text"], line["tag"], line["time"]) == ("", "sila", "13:00")

    def test_every_marker_the_app_writes_is_understood(self, cats):
        markers = [journal.parse_head(f"[{box}] coś", is_cat(cats))[0]["marker"]
                   for box in (" ", "x", "~", "?", "@")]
        # `[@]` is xit's "ongoing" and Diurnus reads it as open; `[~]` is FAILED, not ongoing.
        assert markers == ["open", "done", "failed", "note", "open"]

    def test_a_line_without_a_marker_is_refused_with_a_reason(self, cats):
        line, problem = journal.parse_head("Kupić baterie", is_cat(cats))
        assert line is None and "znacznika" in problem

    def test_a_period_instead_of_a_day_is_refused(self, cats):
        """`-> 2027-01` is a valid xit deadline and not a thing Diurnus can place."""
        line, problem = journal.parse_head("[ ] PLAY -> 2027-01", is_cat(cats))
        assert line is None and "RRRR-MM-DD" in problem

    def test_an_hour_off_the_quarter_is_refused(self, cats):
        line, problem = journal.parse_head("[ ] Cardio -> 2026-12-17T13:07", is_cat(cats))
        assert line is None and "kwadrans" in problem

    def test_an_impossible_date_is_refused(self, cats):
        line, problem = journal.parse_head("[ ] coś -> 2026-02-31", is_cat(cats))
        assert line is None and "nieprawidłowa data" in problem


class TestTextThatLooksLikeStructure:
    """The escapes. A task really called "oddzwonić do #rodzina" must come back whole."""

    def test_a_trailing_category_in_the_text_is_escaped_and_restored(self, cats):
        composed = journal.compose("Oddzwonić do #rodzina", cats=cats)
        assert composed == "[ ] Oddzwonić do \\#rodzina"
        line, _ = journal.parse_head(composed, is_cat(cats))
        assert (line["text"], line.get("tag")) == ("Oddzwonić do #rodzina", None)

    def test_a_trailing_arrow_date_in_the_text_is_escaped_and_restored(self, cats):
        composed = journal.compose("Termin to -> 2027-01-05", cats=cats)
        assert composed == "[ ] Termin to \\-> 2027-01-05"
        line, _ = journal.parse_head(composed, is_cat(cats))
        assert (line["text"], line.get("date")) == ("Termin to -> 2027-01-05", None)

    def test_a_tag_that_is_not_a_category_needs_no_escape(self, cats):
        """Only categories and `#repeat`/`#id`/`#from` are members; other tags stay text."""
        assert journal.compose("Zapytać o #fakturę", cats=cats) == "[ ] Zapytać o #fakturę"


class TestReadingAFile:
    """`parse_items`: continuation lines, groups, and what happens to a line it cannot read."""

    def test_a_day_file_carries_its_day_and_sorts_out_steps_from_description(self, repo, cats):
        (repo / "2026-12-17.xit").write_text(
            "[ ] Przegląd NIU\n"
            "    potrzebny dowód\n"
            "    [ ] Znaleźć dowód rejestracyjny\n"
            "    [x] Zrobić przegląd\n", encoding="utf-8")
        items, errors = journal.read_day("2026-12-17", repo, cats)
        assert errors == []
        [item] = items
        assert item.desc == "potrzebny dowód"
        assert [(s.text, s.done) for s in item.steps] == [
            ("Znaleźć dowód rejestracyjny", False), ("Zrobić przegląd", True)]
        assert item.day == "2026-12-17"

    def test_a_note_has_no_steps_so_a_box_under_it_is_description(self, repo, cats):
        """The app's own rule (`parseItems`: `last.task ? STEP.exec(body) : null`) — a note
        cannot hold a checklist, so a line that looks like one is text."""
        (repo / "2026-12-17.xit").write_text("[?] uwaga\n    [ ] to nie jest krok\n",
                                             encoding="utf-8")
        [item], _ = journal.read_day("2026-12-17", repo, cats)
        assert item.steps == () and item.desc == "[ ] to nie jest krok"

    def test_a_project_group_gives_its_items_the_projects_category(self, repo, cats):
        (repo / config.BACKLOG).write_text(
            "[ ] Zegarki do zegarmistrza\n"
            "\n"
            "KPITech\n"
            "[ ] Implementacja kampanii ad-hoc\n", encoding="utf-8")
        items, errors = journal.read_backlog(repo, cats)
        assert errors == []
        assert [(i.text, i.cat, i.cat_name) for i in items] == [
            ("Zegarki do zegarmistrza", None, None),
            ("Implementacja kampanii ad-hoc", "kpitech", "KPITech")]

    def test_a_blank_line_ends_a_group_so_a_second_title_is_a_title(self, repo, cats):
        (repo / config.BACKLOG).write_text(
            "KPITech\n[ ] jedno\n\n[ ] bez grupy #zakupy\n", encoding="utf-8")
        items, _ = journal.read_backlog(repo, cats)
        assert [(i.text, i.cat) for i in items] == [("jedno", "kpitech"), ("bez grupy", "zakupy")]

    def test_the_backlog_reads_a_lines_date_as_the_next_occurrence(self, repo, cats):
        """No RRULE arithmetic here: the app writes `date: w.next`, so the date IS the answer
        to "when is the next one"."""
        (repo / config.BACKLOG).write_text(
            '[ ] LEASING -> 2027-01-13 #repeat="FREQ=MONTHLY;BYMONTHDAY=13"\n', encoding="utf-8")
        [item], _ = journal.read_backlog(repo, cats)
        assert (item.due, item.repeat) == ("2027-01-13", "FREQ=MONTHLY;BYMONTHDAY=13")

    def test_an_unreadable_line_is_named_and_the_rest_still_reads(self, repo, cats):
        (repo / config.BACKLOG).write_text(
            "[ ] dobra pozycja\n[ ] zła -> 2026-02-31\n[ ] druga dobra\n", encoding="utf-8")
        items, errors = journal.read_backlog(repo, cats)
        assert [i.text for i in items] == ["dobra pozycja", "druga dobra"]
        assert errors == ["BACKLOG.xit:2: nieprawidłowa data „2026-02-31”"]

    def test_an_indented_line_with_nothing_above_it_is_reported(self, repo, cats):
        (repo / config.BACKLOG).write_text("    sierota\n", encoding="utf-8")
        items, errors = journal.read_backlog(repo, cats)
        assert items == [] and "wcięta linia bez pozycji" in errors[0]

    def test_an_item_keeps_its_own_id_and_its_provenance(self, repo, cats):
        (repo / config.BACKLOG).write_text(
            '[ ] PLAY -> 2027-01-05 #repeat="FREQ=MONTHLY" #id=ttoqptmugyij7e\n'
            "[ ] LEASING #from=q3fha5mugyipb4\n", encoding="utf-8")
        items, _ = journal.read_backlog(repo, cats)
        assert items[0].id == "ttoqptmugyij7e"
        assert items[1].frm == "q3fha5mugyipb4"
        # An item with no `#id` is still identifiable, by where it was read from.
        assert items[1].id == "BACKLOG.xit:2"

    def test_an_item_with_no_text_is_spoken_as_its_category(self, repo, cats):
        (repo / "2026-12-17.xit").write_text("[ ] -> 2026-12-17T13:00 #sila\n", encoding="utf-8")
        [item], _ = journal.read_day("2026-12-17", repo, cats)
        assert (item.text, item.spoken) == ("", "Siła")


class TestWhereAnItemSits:
    """An item's own lines in the file, so a change can be spliced in place.

    Needed because editing is positional: the backlog groups by POSITION (an item inside a
    project group carries no tag of its own), so a changed item has to go back exactly where
    it was rather than be appended somewhere correct-looking.
    """

    SRC = ("[ ] pierwsza\n"
           "[ ] druga -> 2027-01-05\n"
           "    opis drugiej\n"
           "    [ ] krok\n"
           "[ ] trzecia\n"
           "\n"
           "KPITech\n"
           "[ ] projektowa\n")

    def items(self, cats):
        found, errors = journal.parse_items(self.SRC, place="backlog", source="BACKLOG.xit",
                                            cats=cats, group_tags={"KPITech": "kpitech"})
        assert errors == []
        return found

    def test_every_item_knows_its_head_line(self, cats):
        assert [i.line for i in self.items(cats)] == [1, 2, 5, 8]

    def test_an_item_with_a_continuation_spans_its_lines(self, cats):
        assert [i.lines for i in self.items(cats)] == [1, 3, 1, 1]

    def test_the_span_covers_exactly_the_item(self, cats):
        """The second item is its head plus two continuation lines — 2, 3 and 4."""
        second = self.items(cats)[1]
        block = self.SRC.split("\n")[second.line - 1:second.line - 1 + second.lines]
        assert block == ["[ ] druga -> 2027-01-05", "    opis drugiej", "    [ ] krok"]


class TestWhichDayIsToday:
    def test_today_is_the_newest_day_file_not_the_clock(self, repo):
        """The app's today is the newest day file; it appears at its own midnight rollover, so
        before anybody opens the app yesterday's file is still today — and still holds the open
        tasks. Asking the clock would ask for a file that is not there."""
        from datetime import date

        for day in ("2026-12-11", "2026-12-15"):
            (repo / f"{day}.xit").write_text("[ ] coś\n", encoding="utf-8")
        assert journal.today(repo, now=date(2026, 12, 17)) == "2026-12-15"

    def test_a_day_file_from_the_future_is_not_today(self, repo):
        from datetime import date

        (repo / "2026-12-17.xit").write_text("[ ] coś\n", encoding="utf-8")
        (repo / "2027-01-01.xit").write_text("[ ] coś\n", encoding="utf-8")
        assert journal.today(repo, now=date(2026, 12, 17)) == "2026-12-17"

    def test_a_journal_with_no_day_files_says_so_rather_than_guessing(self, repo):
        assert journal.today(repo) is None


class TestComposingAnEntry:
    def test_a_task_and_a_note_differ_only_in_the_marker(self, cats):
        assert journal.compose("Kupić baterie", tag="zakupy", cats=cats) == \
            "[ ] Kupić baterie #zakupy"
        assert journal.compose("Sprawdzić termin", kind="note", cats=cats) == \
            "[?] Sprawdzić termin"

    def test_a_category_the_journal_does_not_have_is_refused(self, cats):
        with pytest.raises(journal.WriteRefused, match="kategorii"):
            journal.compose("Kupić baterie", tag="wymyślona", cats=cats)

    def test_an_entry_longer_than_the_cap_is_refused_with_its_length(self, cats):
        with pytest.raises(journal.WriteRefused, match=str(config.NOTE_MAX_CHARS)):
            journal.compose("x" * (config.NOTE_MAX_CHARS + 1), cats=cats)

    def test_a_marker_the_backlog_would_reject_cannot_be_asked_for(self, cats):
        """`[x]` and `[~]` are refused by the app in the backlog ("wykonane nie mieszka w
        backlogu"), so they are not offered here at all."""
        with pytest.raises(journal.WriteRefused, match="rodzaj"):
            journal.compose("Kupić baterie", kind="done", cats=cats)

    def test_newlines_collapse_rather_than_breaking_the_file(self, cats):
        assert journal.compose("dwie\nlinie", cats=cats) == "[ ] dwie linie"


class TestComposingATerm:
    """`-> data[Tgodzina]`, exactly as `line.ts` renders and reads it: a day, optionally a
    full quarter-hour, local wall time and no zone."""

    def test_a_date_is_written_after_the_text_and_before_the_category(self, cats):
        assert journal.compose("Przegląd NIU", due="2027-01-13", tag="rodzina", cats=cats) == \
            "[ ] Przegląd NIU -> 2027-01-13 #rodzina"

    def test_an_hour_joins_the_date_with_a_T(self, cats):
        assert journal.compose("Siłownia", due="2026-10-23T14:15", cats=cats) == \
            "[ ] Siłownia -> 2026-10-23T14:15"

    def test_an_hour_that_is_not_a_full_quarter_is_refused(self, cats):
        with pytest.raises(journal.WriteRefused, match="kwadrans"):
            journal.compose("Siłownia", due="2026-10-23T14:20", cats=cats)

    def test_a_day_that_does_not_exist_is_refused(self, cats):
        with pytest.raises(journal.WriteRefused, match="data"):
            journal.compose("Przegląd", due="2026-02-31", cats=cats)

    def test_an_hour_without_a_day_is_refused(self, cats):
        """`renderItem`: „Godzina wymaga daty”."""
        with pytest.raises(journal.WriteRefused, match="dat"):
            journal.compose("Siłownia", due="14:15", cats=cats)


class TestComposingARepeatRule:
    """`#repeat="RRULE"`, checked here rather than discovered by the app.

    The reader in this module keeps a rule as the string the file carries, so a rule the app
    cannot parse would survive the roll-back and void the WHOLE file for the app. Every
    expected refusal below is the app's own (`src/lib/rrule.ts`, `parseRRule` and `check`).
    """

    def test_a_rule_stands_after_the_date_and_before_the_category(self, cats):
        assert journal.compose("PLAY", due="2027-01-05",
                               repeat="FREQ=MONTHLY;BYMONTHDAY=5", tag="rodzina",
                               cats=cats) == \
            '[ ] PLAY -> 2027-01-05 #repeat="FREQ=MONTHLY;BYMONTHDAY=5" #rodzina'

    def test_the_rrule_prefix_is_accepted_and_dropped(self, cats):
        assert journal.compose("Śmieci", repeat="RRULE:FREQ=WEEKLY;BYDAY=TU", cats=cats) == \
            '[ ] Śmieci #repeat="FREQ=WEEKLY;BYDAY=TU"'

    def test_a_frequency_the_app_does_not_support_is_refused(self, cats):
        with pytest.raises(journal.WriteRefused, match="FREQ=HOURLY"):
            journal.compose("Co godzinę", repeat="FREQ=HOURLY", cats=cats)

    def test_a_rule_without_a_frequency_is_refused(self, cats):
        with pytest.raises(journal.WriteRefused, match="FREQ"):
            journal.compose("Bez reguły", repeat="INTERVAL=2", cats=cats)

    def test_count_and_until_together_are_refused(self, cats):
        with pytest.raises(journal.WriteRefused, match="COUNT i UNTIL"):
            journal.compose("Seria", repeat="FREQ=DAILY;COUNT=3;UNTIL=20270101", cats=cats)

    def test_a_numbered_weekday_outside_monthly_and_yearly_is_refused(self, cats):
        with pytest.raises(journal.WriteRefused, match="2TU"):
            journal.compose("Drugi wtorek", repeat="FREQ=WEEKLY;BYDAY=2TU", cats=cats)

    def test_a_key_the_app_does_not_know_is_refused(self, cats):
        with pytest.raises(journal.WriteRefused, match="BYHOUR"):
            journal.compose("Dziwna", repeat="FREQ=DAILY;BYHOUR=9", cats=cats)

    def test_a_note_may_carry_no_rule(self, cats):
        """The app refuses a dated or repeating note in the backlog (`plugin.yaml`: „a note
        there may carry no date and no rule")."""
        with pytest.raises(journal.WriteRefused, match="[Nn]otatka"):
            journal.compose("Pamiętać", kind="note", repeat="FREQ=DAILY", cats=cats)


class TestComposingADescriptionAndSteps:
    """The continuation lines: four spaces, description first, steps after — `renderItem`'s
    own order and indentation."""

    def test_a_description_follows_the_head_indented_by_four_spaces(self, cats):
        assert journal.compose("Zegarki do zegarmistrza",
                               desc=["M - baterie", "busola - poziomica"], cats=cats) == (
            "[ ] Zegarki do zegarmistrza\n"
            "    M - baterie\n"
            "    busola - poziomica")

    def test_steps_are_checkboxes_in_the_continuation(self, cats):
        assert journal.compose("Przegląd NIU",
                               steps=["Znaleźć dowód rejestracyjny", "Zrobić przegląd"],
                               cats=cats) == (
            "[ ] Przegląd NIU\n"
            "    [ ] Znaleźć dowód rejestracyjny\n"
            "    [ ] Zrobić przegląd")

    def test_a_description_line_that_would_read_as_a_step_is_escaped(self, cats):
        """`escapeDesc`: otherwise the app reads the description as a checklist item."""
        assert journal.compose("Zakupy", desc=["[ ] to jest opis, nie krok"], cats=cats) == (
            "[ ] Zakupy\n"
            "    \\[ ] to jest opis, nie krok")

    def test_an_empty_description_line_is_refused_rather_than_breaking_the_group(self, cats):
        """xit has no empty line inside an item — an empty line ends the group, so a blank
        description line would cut the file in half at that point."""
        with pytest.raises(journal.WriteRefused, match="pusta"):
            journal.compose("Zakupy", desc=["pierwsza", ""], cats=cats)

    def test_a_note_has_no_steps(self, cats):
        """The app's own invariant check: „notatka nie ma kroków”."""
        with pytest.raises(journal.WriteRefused, match="krok"):
            journal.compose("Pamiętać", kind="note", steps=["cokolwiek"], cats=cats)

    def test_the_whole_item_round_trips_through_the_reader(self, repo, cats):
        """Written here, read back by the module the app's own format test mirrors."""
        line = journal.compose("Przegląd NIU", due="2027-01-13",
                               repeat="FREQ=YEARLY", tag="rodzina",
                               desc=["dowód w szufladzie"], steps=["Zadzwonić"], cats=cats)
        items, errors = journal.parse_items(line + "\n", place="backlog",
                                            source="BACKLOG.xit", cats=cats)
        assert errors == []
        assert len(items) == 1
        item = items[0]
        assert item.text == "Przegląd NIU"
        assert item.due == "2027-01-13"
        assert item.repeat == "FREQ=YEARLY"
        assert item.cat == "rodzina"
        assert item.desc == "dowód w szufladzie"
        assert [(s.text, s.done) for s in item.steps] == [("Zadzwonić", False)]


class TestWritingToTheBacklog:
    def test_an_entry_lands_at_the_end_of_the_head_group(self, repo, cats):
        """Not at the end of the FILE, which is inside whatever project group is last there."""
        (repo / config.BACKLOG).write_text(
            "[ ] pierwsza\n\nKPITech\n[ ] projektowa\n", encoding="utf-8")
        journal.append_to_backlog(["[ ] nowa #zakupy"], repo, cats)
        assert (repo / config.BACKLOG).read_text(encoding="utf-8") == (
            "[ ] pierwsza\n[ ] nowa #zakupy\n\nKPITech\n[ ] projektowa\n")

    def test_a_file_with_no_groups_takes_the_entry_at_the_end(self, repo, cats):
        (repo / config.BACKLOG).write_text("[ ] pierwsza\n", encoding="utf-8")
        journal.append_to_backlog(["[ ] druga"], repo, cats)
        assert (repo / config.BACKLOG).read_text(encoding="utf-8") == "[ ] pierwsza\n[ ] druga\n"

    def test_an_empty_backlog_is_a_normal_first_write(self, repo, cats):
        (repo / config.BACKLOG).write_text("", encoding="utf-8")
        journal.append_to_backlog(["[ ] pierwsza"], repo, cats)
        assert (repo / config.BACKLOG).read_text(encoding="utf-8") == "[ ] pierwsza\n"

    def test_a_write_that_would_break_the_file_is_rolled_back(self, repo, cats):
        """The app rejects a whole file over one bad line, and that file also feeds the
        calendar import — so the cost of being wrong is the journal AND the calendar."""
        before = "[ ] pierwsza\n"
        (repo / config.BACKLOG).write_text(before, encoding="utf-8")
        with pytest.raises(journal.WriteRefused, match="zepsułby"):
            journal.append_to_backlog(["[ x] to się nie sparsuje"], repo, cats)
        assert (repo / config.BACKLOG).read_text(encoding="utf-8") == before

    def test_a_file_that_was_already_unreadable_still_takes_a_good_entry(self, repo, cats):
        """The rule is "adds no error", not "the file is clean": a journal with one odd line
        somewhere must not become unwritable until somebody fixes it by hand."""
        (repo / config.BACKLOG).write_text("[ ] dobra\n[ ] zła -> 2026-02-31\n",
                                           encoding="utf-8")
        journal.append_to_backlog(["[ ] nowa"], repo, cats)
        assert "[ ] nowa" in (repo / config.BACKLOG).read_text(encoding="utf-8")

    def test_an_item_with_continuation_lines_stays_whole_in_the_head_group(self, repo, cats):
        """A composed item is now several lines, and they must land TOGETHER above the first
        project group -- a continuation line left behind would attach to another item."""
        (repo / config.BACKLOG).write_text(
            "[ ] pierwsza\n\nKPITech\n[ ] projektowa\n", encoding="utf-8")
        item = journal.compose("Przegląd NIU", due="2027-01-13",
                               desc=["dowód w szufladzie"], steps=["Zadzwonić"], cats=cats)
        journal.append_to_backlog([item], repo, cats)
        assert (repo / config.BACKLOG).read_text(encoding="utf-8") == (
            "[ ] pierwsza\n"
            "[ ] Przegląd NIU -> 2027-01-13\n"
            "    dowód w szufladzie\n"
            "    [ ] Zadzwonić\n"
            "\nKPITech\n[ ] projektowa\n")
        items, errors = journal.parse_items(
            (repo / config.BACKLOG).read_text(encoding="utf-8"), place="backlog",
            source=config.BACKLOG, cats=cats, group_tags=journal.projects(repo))
        assert errors == []
        assert [i.text for i in items] == ["pierwsza", "Przegląd NIU", "projektowa"]

    def test_writing_nothing_touches_nothing(self, repo, cats):
        (repo / config.BACKLOG).write_text("[ ] pierwsza\n", encoding="utf-8")
        assert journal.append_to_backlog(["", "   "], repo, cats) == []
        assert (repo / config.BACKLOG).read_text(encoding="utf-8") == "[ ] pierwsza\n"


class TestWhatTheModelMayAskFor:
    """`tools.entries`: the request the model sends, turned into lines, with no git in sight.

    The handler around it pulls, appends, commits and pushes; this is the part that decides
    WHAT gets written, which is the part a mishearing reaches.
    """

    def test_a_plain_list_of_strings_still_works(self, cats):
        from diurnus import tools

        assert tools.entries({"items": ["Kupić baterie", "Oddzwonić"]}, cats) == [
            "[ ] Kupić baterie", "[ ] Oddzwonić"]

    def test_the_call_level_kind_and_category_are_the_default(self, cats):
        from diurnus import tools

        assert tools.entries({"items": ["Pamiętać o kluczach"], "kind": "note",
                              "category": "rodzina"}, cats) == ["[?] Pamiętać o kluczach #rodzina"]

    def test_an_item_may_carry_its_own_term_and_continuation(self, cats):
        from diurnus import tools

        assert tools.entries({"items": [
            {"text": "Przegląd NIU", "due": "2027-01-13",
             "desc": ["dowód w szufladzie"], "steps": ["Zadzwonić"]},
        ]}, cats) == ["[ ] Przegląd NIU -> 2027-01-13\n    dowód w szufladzie\n    [ ] Zadzwonić"]

    def test_an_item_may_override_the_category_and_the_kind(self, cats):
        """One recording yields a shopping item and a family item; one call writes both."""
        from diurnus import tools

        assert tools.entries({"items": [
            {"text": "Baterie do wagi", "category": "zakupy"},
            {"text": "Urodziny Marty 12.03", "kind": "note"},
        ], "category": "rodzina"}, cats) == [
            "[ ] Baterie do wagi #zakupy", "[?] Urodziny Marty 12.03 #rodzina"]

    def test_a_category_is_resolved_by_its_display_name_too(self, cats):
        """The model hears „zakupy” and the table has both the tag and the name."""
        from diurnus import tools

        assert tools.entries({"items": [{"text": "Chleb", "category": "Zakupy"}]}, cats) == [
            "[ ] Chleb #zakupy"]

    def test_a_category_the_journal_does_not_have_is_refused_by_name(self, cats):
        from diurnus import tools
        from diurnus import journal as j

        with pytest.raises(j.WriteRefused, match="wymyślona"):
            tools.entries({"items": [{"text": "Coś", "category": "wymyślona"}]}, cats)

    def test_an_item_with_no_text_at_all_is_refused(self, cats):
        from diurnus import tools
        from diurnus import journal as j

        with pytest.raises(j.WriteRefused, match="pust"):
            tools.entries({"items": [{"due": "2027-01-13"}]}, cats)


class TestChangingAnItemThatIsAlreadyThere:
    """`edit_in_backlog`: the second half of the write surface (decision 0007, ticket 07).

    Addressed by the identifier the READER handed out, which is the app's `#id=` only for a
    recurring item — the real journal carries one on three items out of seven — and otherwise
    `BACKLOG.xit:<n>`, an ordinal that moves when anything above it is added or removed. So
    every change also states the text it expects to find, and a mismatch is a refusal rather
    than a write to the wrong line.
    """

    SRC = ("[ ] pierwsza\n"
           "[ ] Przegląd NIU\n"
           "    dowód w szufladzie\n"
           "[ ] PLAY -> 2027-01-05 #repeat=\"FREQ=MONTHLY;BYMONTHDAY=5\" #id=abc123\n"
           "\n"
           "KPITech\n"
           "[ ] projektowa\n")

    @pytest.fixture
    def filled(self, repo):
        (repo / config.BACKLOG).write_text(self.SRC, encoding="utf-8")
        return repo

    def test_the_text_changes_and_nothing_else_moves(self, filled, cats):
        journal.edit_in_backlog("BACKLOG.xit:2", "Przegląd NIU",
                                {"text": "Przegląd NIU do 20 stycznia"}, filled, cats)
        assert (filled / config.BACKLOG).read_text(encoding="utf-8") == self.SRC.replace(
            "[ ] Przegląd NIU\n", "[ ] Przegląd NIU do 20 stycznia\n")

    def test_a_term_can_be_added_to_an_item_that_had_none(self, filled, cats):
        journal.edit_in_backlog("BACKLOG.xit:2", "Przegląd NIU",
                                {"due": "2027-01-13"}, filled, cats)
        assert "[ ] Przegląd NIU -> 2027-01-13" in (filled / config.BACKLOG).read_text("utf-8")

    def test_an_empty_value_clears_a_field_rather_than_writing_it_empty(self, filled, cats):
        journal.edit_in_backlog("abc123", "PLAY", {"due": ""}, filled, cats)
        line = next(row for row in (filled / config.BACKLOG).read_text("utf-8").splitlines()
                    if "PLAY" in row)
        assert "->" not in line and '#repeat="FREQ=MONTHLY;BYMONTHDAY=5"' in line

    def test_the_apps_own_id_survives_a_change(self, filled, cats):
        """`#id=` is the repeat pattern's identifier: losing it would orphan every copy the
        app has already made from it."""
        journal.edit_in_backlog("abc123", "PLAY", {"text": "PLAY abonament"}, filled, cats)
        assert "#id=abc123" in (filled / config.BACKLOG).read_text("utf-8")

    def test_the_continuation_goes_with_it(self, filled, cats):
        journal.edit_in_backlog("BACKLOG.xit:2", "Przegląd NIU",
                                {"desc": ["dowód w schowku w aucie"]}, filled, cats)
        body = (filled / config.BACKLOG).read_text("utf-8")
        assert "    dowód w schowku w aucie\n" in body and "szufladzie" not in body

    def test_an_item_in_a_project_group_stays_in_its_group(self, filled, cats):
        """Group membership is positional — the app strips a project's tag from the line — so
        a changed item goes back exactly where it was, and gains no tag of its own."""
        journal.edit_in_backlog("BACKLOG.xit:4", "projektowa",
                                {"text": "projektowa inaczej"}, filled, cats)
        body = (filled / config.BACKLOG).read_text("utf-8")
        assert body.endswith("KPITech\n[ ] projektowa inaczej\n")
        assert "#kpitech" not in body


class TestWhatAnEditRefuses:
    SRC = TestChangingAnItemThatIsAlreadyThere.SRC

    @pytest.fixture
    def filled(self, repo):
        (repo / config.BACKLOG).write_text(self.SRC, encoding="utf-8")
        return repo

    def test_text_that_is_not_there_any_more_is_a_refusal_not_a_write(self, filled, cats):
        """The ordinal moved under the model: somebody added an item above it between the
        read and the write."""
        with pytest.raises(journal.WriteRefused, match="nie zgadza"):
            journal.edit_in_backlog("BACKLOG.xit:2", "Coś zupełnie innego",
                                    {"text": "cokolwiek"}, filled, cats)
        assert (filled / config.BACKLOG).read_text("utf-8") == self.SRC

    def test_an_identifier_nothing_carries_is_a_refusal(self, filled, cats):
        with pytest.raises(journal.WriteRefused, match="nie ma"):
            journal.edit_in_backlog("zzz999", "PLAY", {"text": "x"}, filled, cats)
        assert (filled / config.BACKLOG).read_text("utf-8") == self.SRC

    def test_a_change_that_would_break_the_file_is_rolled_back(self, filled, cats):
        with pytest.raises(journal.WriteRefused):
            journal.edit_in_backlog("abc123", "PLAY",
                                    {"repeat": "FREQ=HOURLY"}, filled, cats)
        assert (filled / config.BACKLOG).read_text("utf-8") == self.SRC

    def test_changing_nothing_is_refused_rather_than_committed(self, filled, cats):
        with pytest.raises(journal.WriteRefused, match="nic"):
            journal.edit_in_backlog("BACKLOG.xit:2", "Przegląd NIU", {}, filled, cats)


class TestRemovingAnItem:
    SRC = TestChangingAnItemThatIsAlreadyThere.SRC

    @pytest.fixture
    def filled(self, repo):
        (repo / config.BACKLOG).write_text(self.SRC, encoding="utf-8")
        return repo

    def test_an_item_and_its_continuation_go_together(self, filled, cats):
        journal.drop_from_backlog("BACKLOG.xit:2", "Przegląd NIU", filled, cats)
        body = (filled / config.BACKLOG).read_text("utf-8")
        assert "Przegląd NIU" not in body and "szufladzie" not in body
        assert body.startswith("[ ] pierwsza\n[ ] PLAY")

    def test_the_group_below_survives(self, filled, cats):
        journal.drop_from_backlog("BACKLOG.xit:2", "Przegląd NIU", filled, cats)
        assert (filled / config.BACKLOG).read_text("utf-8").endswith(
            "\nKPITech\n[ ] projektowa\n")

    def test_removing_the_last_item_of_a_group_leaves_the_file_readable(self, filled, cats):
        journal.drop_from_backlog("BACKLOG.xit:4", "projektowa", filled, cats)
        items, errors = journal.parse_items((filled / config.BACKLOG).read_text("utf-8"),
                                            place="backlog", source=config.BACKLOG, cats=cats,
                                            group_tags={"KPITech": "kpitech"})
        assert errors == [] and [i.text for i in items] == ["pierwsza", "Przegląd NIU", "PLAY"]

    def test_text_that_does_not_match_removes_nothing(self, filled, cats):
        with pytest.raises(journal.WriteRefused, match="nie zgadza"):
            journal.drop_from_backlog("BACKLOG.xit:2", "pierwsza", filled, cats)
        assert (filled / config.BACKLOG).read_text("utf-8") == self.SRC


class TestTheSettingsFile:
    def test_a_missing_settings_file_reads_every_tag_as_text(self, tmp_path):
        """Wrong, but wrong in the direction that invents nothing: a tag demoted to text is
        visible in the answer, a text promoted to a category silently changes the item."""
        assert journal.categories(tmp_path) == {}
        assert journal.projects(tmp_path) == {}

    def test_only_project_categories_are_group_titles(self, repo):
        assert journal.projects(repo) == {"KPITech": "kpitech"}

    def test_a_journal_in_the_other_notation_is_recognised(self, tmp_path):
        (tmp_path / config.SETTINGS).write_text('format = "md"\n', encoding="utf-8")
        assert journal.is_xit(tmp_path) is False
        assert journal.is_xit(repo=tmp_path / "nope") is True  # absent: assume the normal one



class TestWhatTheReadersHandOver:
    """`_payload`: an item as the model sees it."""

    def test_an_item_carries_the_identifier_the_writers_ask_for(self, repo, cats):
        """`diurnus_edit` and `diurnus_drop` require the `id` "exactly as diurnus_backlog
        returned it", so a payload without one leaves both tools uncallable."""
        from diurnus import tools

        (repo / config.BACKLOG).write_text(
            '[ ] PLAY -> 2027-01-05 #repeat="FREQ=MONTHLY" #id=abc123\n'
            "[ ] Przegląd NIU\n", encoding="utf-8")
        items, _ = journal.read_backlog(repo, cats)
        assert [tools._payload(i)["id"] for i in items] == ["abc123", "BACKLOG.xit:2"]


class TestTheReadOnlySwitch:
    """`settings` plus `register`: which tools a profile gets, decided by its own home.

    The switch exists for one reason: buddy answers out loud in two seconds, which it can only
    do with `enable_thinking: false`, and a model that does not think has no business
    committing to a git repository. Mail and the calendar need no such switch — neither can
    write anything at all.
    """

    def test_a_home_with_no_file_keeps_the_writer(self, tmp_path):
        """The orchestrator's home has no diurnus.yaml, and that must mean "everything"."""
        from diurnus import settings

        assert settings.read_only(settings.load(tmp_path / "absent.yaml")) is False

    def test_read_only_is_read_from_the_profiles_own_file(self, tmp_path):
        from diurnus import settings

        path = tmp_path / "diurnus.yaml"
        path.write_text("read_only: true\n", encoding="utf-8")
        assert settings.read_only(settings.load(path)) is True

    def test_a_broken_file_is_not_swallowed(self, tmp_path):
        """The one case this does not forgive: a typo in the profile that is supposed to be
        read-only would otherwise hand the robot a writer."""
        import pytest as _pytest

        from diurnus import settings

        path = tmp_path / "diurnus.yaml"
        path.write_text("- to nie jest mapa\n", encoding="utf-8")
        with _pytest.raises(ValueError, match="mapping"):
            settings.load(path)

    def test_a_read_only_profile_never_registers_the_writer(self, tmp_path, monkeypatch):
        """Not disabled, not guarded inside the handler: absent. A tool that is not there
        cannot be called by a model that misread its own instructions."""
        import diurnus

        monkeypatch.setenv("TRISMEGISTOS_DIURNUS_CONFIG", str(tmp_path / "diurnus.yaml"))
        (tmp_path / "diurnus.yaml").write_text("read_only: true\n", encoding="utf-8")
        registered = []
        diurnus.register(_Ctx(registered))
        assert registered == list(diurnus.READERS)
        assert not {"diurnus_note", "diurnus_edit", "diurnus_drop"} & set(registered)

    def test_a_writing_profile_registers_every_tool(self, tmp_path, monkeypatch):
        import diurnus

        monkeypatch.setenv("TRISMEGISTOS_DIURNUS_CONFIG", str(tmp_path / "absent.yaml"))
        registered = []
        diurnus.register(_Ctx(registered))
        assert registered == ["diurnus_today", "diurnus_backlog", "diurnus_note",
                              "diurnus_edit", "diurnus_drop"]

    def test_every_schema_has_a_handler(self, tmp_path, monkeypatch):
        """`register` skips a schema whose handler is missing with a warning, so a typo in
        either table would withhold a tool quietly."""
        from diurnus import schemas, tools

        assert {s["name"] for s in schemas.ALL} == set(tools.HANDLERS)


class _Ctx:
    """The plugin context, reduced to the one call `register` makes."""

    def __init__(self, sink):
        self._sink = sink

    def register_tool(self, name, **_):
        self._sink.append(name)
