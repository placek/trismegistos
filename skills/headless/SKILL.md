---
name: headless
description: "Drive a headless browser (playwright-cli) as a project's UI seam. Use when the acceptance seam is a rendered page; no browser is installed yet."
metadata:
  hermes:
    tags: [rule]
---

# Headless Browser

The highest seam for a browser project is the rendered page. This skill drives
a real headless Chromium through **playwright-cli** (the CLI+skill form
Microsoft recommends for coding agents over the MCP form: no tool schemas and
no accessibility trees loaded into context — concise commands instead). The
browser works on the accessibility tree, not pixels: no screenshots, no vision
model.

## Setup — lazy, and a ticket, not a drive-by

**There is no browser yet.** The place prepared for it is `sandbox/Dockerfile`,
which is where `terminal()` runs again (decision 0005), so the open question
0004 raised — host or image — is closed: the image. When the first
browser-facing project lands:

1. Open a ticket for it (`docs/issues/`): add a headless Chromium plus
   `playwright-cli` to `sandbox/Dockerfile`, rebuild with `make install`, and
   extend `make check` to prove the binary is reachable from inside the image.
2. Until that ticket is done, browser verification is **not possible**, and a
   ticket that needs it is blocked on it — say so plainly instead of
   approximating with HTTP assertions.

## Running

- **Headless, always, inside the sandbox.** No display, no window, no host
  browser. It is a process in the container like any test runner.
- **Isolated by default.** Each verification run is a fresh in-memory profile
  (`--isolated` / the CLI's equivalent). Closing the browser loses its state;
  that is the point. A persistent profile (`--user-data-dir`) is for a
  deliberate, named reason, and one profile serves one client at a time.
- **Auth via storage state, never via chat.** For flows behind login: a
  storage-state JSON (cookies + local storage) is loaded into the isolated
  context. The state comes from the project's own test fixtures — if the
  project has real UI tests, its login fixture is already this file — or is
  generated once by a scripted login. Credentials are a file in the sandbox with
  the same trust boundary as any fixture: never pasted into conversation, never
  committed, deleted to wipe.
- **One browser per run.** Sequential runs only (one slot, one browser); a
  second concurrent client needs its own isolated context or its own data dir.
- **Idle timeout on.** The browser closes after inactivity (default 1 h
  headless) and relaunches on the next call, so it does not sit holding
  memory.

## In the pipeline

The browser is the **UI seam** for `tdd` and `ship` on browser-facing projects:
an acceptance test at this seam asserts what the actor sees (visible element,
visible text, a filled value), driven and asserted through the CLI's
navigate/act/verify commands. A claim like "the page renders correctly" is a
completion claim and meets `verify`'s gate like any other: those commands run
in this session, their output read.
