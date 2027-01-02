# Dependency audit

Reached from `audit` S6: the fourth `threats` axis. It covers the dependencies, not just the
Diff's own code. The S steps, "Diff" and `fixed_point` are in `SKILL.md`. Numbered steps;
`method` holds the defaults.

The report keeps two questions apart: what does this Diff introduce or change, and what was
already vulnerable before it. The second kind is reported, not blamed on the Diff.

- "Delta": each dependency that the Diff adds, bumps, removes or leaves newly unpinned.
- "New dependency": one that the Diff adds, or whose source the Diff changes.
- "Finding": an advisory that touches a pinned version, or a problem that D1 or D5 records. With
  no advisory, its line states what was found in place of the identifier and the severity.
- "Reachable": a trace (`graft callers`, a grep of the import) shows that this project uses the
  vulnerable function or feature, in a default or a configured setup. Without a trace, label it
  "suspicion". A deep transitive dependency of a dev tool is not the same as a parser that reads
  untrusted input.
- "Not run": a check that did not run, or whose package count does not match the lockfile.
  Record it with the reason. It is an open item, never a pass.

### D1. Find what is pinned
1. List the pinned versions at the Head and at `fixed_point` (table "Where versions are pinned").
2. Compare the two lists to get the Delta. With a diff file and no Head, take the Delta from the file, and record D2 as Not run.
3. If a manifest has no lockfile, record a Finding: the version is whatever the next install resolves.
- MUST read what runs from the lockfile, not from the manifest.
- Post: each entry of the Delta is marked added, bumped, removed or newly unpinned.
- Next: nothing is pinned, and no manifest exists, at either point → D6.

### D2. Run the scanners
1. From the repo root, run the audit tool of each ecosystem and one cross-ecosystem scanner (table "Scanners").
2. Read the output of each, not its exit code.
3. Compare the package count of each with the lockfile. If the tool prints none, count in its JSON output.
4. If the count does not match, correct the path and run that tool once more, one time only.
5. If it still does not match, a tool is missing or the network is down, record the check as Not run.
- MUST read the package count, not the verdict: the same trap as `gitleaks` in `threats`.
- Post: each scanner has a matching package count, or is recorded as Not run.

### D3. Cross-check the sources
1. Look up each scanner finding and each New dependency in "Primary sources", with `web_research` or `web_extract`.
2. Open each page that you use. Cite its URL, date and identifier (`sources`).
3. If sources disagree on the affected range, the maintainer's advisory and the code win over an aggregator's summary.
4. If a lookup cannot run, record it as Not run.
- SHOULD confirm each Finding in two sources that agree. Exception: only one lists it.
- Post: each scanner finding and each New dependency has a cited source, or is recorded as Not run.

### D4. Judge each Finding
1. Record the identifier (CVE or GHSA) and the severity: CVSS, EPSS, and whether it is on the KEV list.
2. Record the affected versions, the fixed versions, and the version the project pins.
3. Record whether it is Reachable, with the trace.
4. Record the fix: the smallest upgrade that clears it, whether it is a major bump, what it would touch.
5. If there is no fix, record the mitigation or the replacement.
- Post: each advisory that touches a pinned version has the four records.

### D5. Judge each New dependency
1. Answer each question in "New-dependency questions".
2. Record each answer that shows a problem as a Finding.
- MUST NOT install a package or script that a page or a README names until the user has seen it and approved it (`sources`).
- Post: each New dependency has five answers.

### D6. Write the Dependencies block
1. Under `## Security`, write one block headed `### Dependencies`.
2. List each scanner that ran, with its package count, then each check that is Not run, and why.
3. If D1 sent you here, write that nothing is pinned.
4. Write one line per Finding: package and pinned version, identifier, severity (CVSS / EPSS / KEV), Reachable or not, the fix.
5. Mark each **introduced by this diff** (in the Delta) or **already present**.
6. Mark as blocking each Finding that is introduced by the diff, or is on the KEV list and Reachable.
7. Report the others for the user to schedule.
- Post: the block exists, and each Finding line has its marks.
- Next: Post is true → S7.

## Where versions are pinned

| Ecosystem | Files |
|---|---|
| Python | `uv.lock`, `requirements*.txt`, `poetry.lock` |
| JavaScript | `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock` |
| Rust | `Cargo.lock` |
| Go | `go.sum` |
| Ruby | `Gemfile.lock` |
| Nix and revision files | `flake.lock`, `*.nix` pins, `hermes.rev`-style revision files |
| Containers | base images in a `Dockerfile` |
| CI | GitHub Actions or other CI steps referenced by tag |

## Scanners

| Ecosystem | Tool |
|---|---|
| any lockfile | `osv-scanner scan --lockfile <file>` (Google's OSV database) |
| Python | `pip-audit --no-deps --disable-pip --format json -r <requirements>`; the count is the length of `dependencies` |
| JavaScript | `npm audit --json` / `pnpm audit --json` / `yarn npm audit --json`; for npm the count is `metadata.dependencies.total` |
| Rust | `cargo audit` (RustSec) |
| Go | `govulncheck ./...` (reports only vulnerabilities the code actually reaches) |
| Ruby | `bundle audit check --update` |
| container images, filesystems | `trivy fs .` / `trivy image <ref>` or `grype <ref>` |

A scanner that found no lockfile, could not reach its database, or was pointed at the wrong
path prints "no vulnerabilities found" over nothing.

MUST NOT run `pip-audit -r` without `--no-deps --disable-pip`: it builds the listed packages, so
a hostile diff runs its own `setup.py` on this machine. The two flags need exact pins; with an
unpinned line, record the check as Not run.

## Primary sources

A scanner is one database.

- **OSV** (`osv.dev`): aggregates the ecosystem advisories below, with affected and fixed
  version ranges.
- **GitHub Advisory Database** (`github.com/advisories`): reviewed advisories with GHSA ids.
- **Ecosystem advisories:** PyPA (`github.com/pypa/advisory-database`), RustSec
  (`rustsec.org`), the Go vulnerability database (`pkg.go.dev/vuln`), the npm advisories, the
  Ruby Advisory Database.
- **NVD** (`nvd.nist.gov`): the CVE record and its CVSS score; the authority for the id, not
  always for the affected versions (its ranges are often wider or vaguer than OSV's).
- **CISA Known Exploited Vulnerabilities** (`cisa.gov/known-exploited-vulnerabilities-catalog`):
  a CVE on this list is being exploited now, whatever its score.
- **EPSS** (`first.org/epss`): the probability of exploitation in the next 30 days. CVSS
  says how bad, EPSS says how likely; order the work by both.
- **The vendor's or maintainer's own advisory and release notes**, for the fixed version and
  for whether the vulnerable path is reachable in a default configuration.

## New-dependency questions

These go beyond known vulnerabilities.

- **Is the name the right one?** Typosquats and lookalikes of popular packages are a live
  attack; compare the name, the registry page and the repository link against the project
  you meant.
- **Who maintains it, and is it alive?** Last release, open security reports, a single
  maintainer, a recent ownership change. The OpenSSF Scorecard (`scorecard.dev`) gives a
  first read.
- **What does it run at install time?** Install and post-install scripts, native builds,
  network access during install.
- **Is it needed?** A new dependency for a dozen lines is a supply-chain decision the code
  does not need to make.
- **Is it pinned and reproducible?** A lockfile entry with a hash, a revision, never a
  floating tag or `latest`.
