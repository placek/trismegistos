# Dependency audit

Reached from `audit` S6: the fourth `threats` axis, dependencies. The Security Axis of
`audit` includes the dependencies, not just the Diff's own code. A term with a capital that
is not defined here is defined in `SKILL.md`. The S steps and STOP are in `SKILL.md` too.
MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

The report keeps two questions apart: what does this Diff introduce or change, and what
was already vulnerable before it. The first kind can block. The second kind is reported,
not blamed on the Diff.

## Definitions
- "Pin": an entry that fixes a version: a lockfile entry, a `*.nix` pin, a revision file, a container base image, a CI step referenced by tag. The table "Where versions are pinned" lists the files.
- "Delta": each dependency that the Diff adds, bumps, removes or leaves newly unpinned. The Delta is the Diff's responsibility.
- "Introduced": in the Delta. "Already present": pinned at `fixed_point` and not in the Delta.
- "New dependency": a dependency that the Diff adds, or whose source the Diff changes.
- "Finding": an advisory that touches a pinned version, or a fact that D1 or D5 records as a Finding. A Finding from D1 or D5 has no advisory: its line states what was found in place of the identifier and the severity.
- "Primary source": a source in the section "Primary sources".
- "Reachable": a trace (`graft callers`, a grep of the import) shows that this project uses the vulnerable function or feature, in a default or a configured setup. Without a trace, the label is "suspicion", as for any `threats` finding. A deep transitive dependency of a dev tool is not the same as a parser that reads untrusted input.
- "Blocks": the Finding is Introduced, or it is on the KEV list and Reachable.
- "Not run": a scanner or lookup that did not run, or a scanner whose package count does not match the lockfile. It is an open item, never a pass.

## Steps

### D1. Find what is pinned
- Pre: S6 Post is true.
- Do:
  1. List the ecosystems from the lockfiles and manifests at `HEAD`.
  2. List the ecosystems from the lockfiles and manifests at `fixed_point`.
  3. Compare the two lists to get the Delta.
  4. If a manifest has no lockfile, record a Finding: the version is whatever the next install resolves.
- Constraints: You MUST read what runs from the lockfile, not from the manifest.
- Post: Each entry of the Delta is marked added, bumped, removed or newly unpinned.
- Next:
  | Result | Go to |
  |---|---|
  | No lockfile, manifest or Pin exists at `HEAD` or at `fixed_point` | D6 |
  | Post is true | D2 |
  | Anything else | STOP |

### D2. Run the scanners
- Pre: D1 Post is true.
- Do:
  1. From the repo root, run the audit tool of each ecosystem (table "Scanners").
  2. From the repo root, run one cross-ecosystem scanner (table "Scanners").
  3. Read the output of each tool, not its exit code.
  4. Confirm that each tool names how many packages it scanned.
  5. Confirm that the number matches the lockfile.
  6. If the number does not match, run that tool one more time with the corrected path.
  7. If the number still does not match, record the check as Not run, with the reason.
  8. If a tool is missing or the network is down, record the check as Not run, with the reason.
- Constraints:
  - You MUST read the package count, not the verdict: the same trap as `gitleaks` in `threats`.
  - You MUST NOT report a check that is Not run as a pass.
  - You MUST NOT do sub-step 6 more than 1 time for each tool.
- Post: Each scanner has a package count that matches its lockfile, or is recorded as Not run.
- Next: Post is true → D3. Anything else → STOP.

### D3. Cross-check the Primary sources
- Pre: D2 Post is true.
- Do:
  1. Look up each scanner finding and each New dependency in the Primary sources.
  2. Use `web_research` or `web_extract` for each lookup.
  3. Open each page that you use (`sources`).
  4. Cite the URL, the date and the identifier of each page (`sources`).
  5. If sources disagree on the affected range, use the maintainer's advisory and the code, not an aggregator's summary.
  6. If a lookup cannot run, record it as Not run, with the reason.
- Constraints: You SHOULD confirm each Finding in two Primary sources that agree. Exception: only one Primary source lists it.
- Post: Each scanner finding and each New dependency has one cited source or more, or is recorded as Not run.
- Next: Post is true → D4. Anything else → STOP.

### D4. Judge each Finding
- Pre: D3 Post is true.
- Do:
  1. Record the identifier (CVE or GHSA) and the severity: CVSS, EPSS, and whether it is on the KEV list.
  2. Record the affected versions, the fixed versions, and the version the project pins.
  3. Record whether the Finding is Reachable, with the trace.
  4. Record the fix: the smallest upgrade that clears it, whether it is a major bump, what it would touch.
  5. If there is no fix, record the mitigation or the replacement.
- Post: Each advisory that touches a pinned version has the four records.
- Next: Post is true → D5. Anything else → STOP.

### D5. Judge each New dependency
- Pre: D4 Post is true.
- Do:
  1. Answer each question in the section "New-dependency questions" for each New dependency.
  2. Record each answer that shows a problem as a Finding.
- Constraints: You MUST NOT install a package or script that a page or a README names until the user has seen it and approved it (`sources`).
- Post: Each New dependency has five answers.
- Next: Post is true → D6. Anything else → STOP.

### D6. Write the Dependencies block
- Pre: D5 Post is true, or D1 sent you here.
- Do:
  1. Under `## Security`, write one block headed `### Dependencies`.
  2. List each scanner that ran, with the package count it reported.
  3. List each check that is Not run, and why.
  4. If D1 sent you here, write that nothing is pinned.
  5. Write one line per Finding: package and pinned version, identifier, severity (CVSS / EPSS / KEV), Reachable or not, the fix.
  6. Mark each Finding **introduced by this diff** or **already present**.
  7. Mark each Finding that Blocks.
  8. Report each other Finding for the user to schedule.
- Post: The block exists, and each Finding line has its mark.
- Next: Post is true → S7. Anything else → STOP.

## Where versions are pinned

Used in D1.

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

Used in D2.

| Ecosystem | Tool |
|---|---|
| any lockfile | `osv-scanner scan --lockfile <file>` (Google's OSV database) |
| Python | `pip-audit -r <requirements>` or `uv`'s equivalent |
| JavaScript | `npm audit --omit=dev` / `pnpm audit` / `yarn npm audit` |
| Rust | `cargo audit` (RustSec) |
| Go | `govulncheck ./...` (reports only vulnerabilities the code actually reaches) |
| Ruby | `bundle audit check --update` |
| container images, filesystems | `trivy fs .` / `trivy image <ref>` or `grype <ref>` |

A scanner that found no lockfile, could not reach its database, or was pointed at the wrong
path prints "no vulnerabilities found" over nothing.

## Primary sources

Used in D3. A scanner is one database.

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

Used in D5. These go beyond known vulnerabilities.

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
