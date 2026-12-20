# Dependency audit

The Security axis of `audit` includes the dependencies, not just the diff's own code. Two
questions, kept apart in the report: **what does this diff introduce or change**, and **what
was already vulnerable before it**. A blocking finding is the first kind; the second is
reported, not blamed on the diff.

## 1. Find what is pinned

List the ecosystems from the lockfiles and manifests, at `HEAD` and at the fixed point:
`uv.lock` / `requirements*.txt` / `poetry.lock` (Python), `package-lock.json` /
`pnpm-lock.yaml` / `yarn.lock` (JavaScript), `Cargo.lock`, `go.sum`, `Gemfile.lock`,
`flake.lock` / `*.nix` pins and `hermes.rev`-style revision files, container base images in a
`Dockerfile`, and GitHub Actions or other CI steps referenced by tag. The **lockfile**, not
the manifest, says what actually runs. A manifest with no lockfile is itself a finding: the
version is whatever the next install resolves.

Diff the two sets. The *delta* (added, bumped, removed, newly unpinned) is the diff's
responsibility; the rest is the baseline.

## 2. Run the scanners

Use the ecosystem's own audit tool and one cross-ecosystem scanner, from the repo root, and
read the output, not the exit code:

| Ecosystem | Tool |
|---|---|
| any lockfile | `osv-scanner scan --lockfile <file>` (Google's OSV database) |
| Python | `pip-audit -r <requirements>` or `uv`'s equivalent |
| JavaScript | `npm audit --omit=dev` / `pnpm audit` / `yarn npm audit` |
| Rust | `cargo audit` (RustSec) |
| Go | `govulncheck ./...` (reports only vulnerabilities the code actually reaches) |
| Ruby | `bundle audit check --update` |
| container images, filesystems | `trivy fs .` / `trivy image <ref>` or `grype <ref>` |

**Read the package count, not the verdict**, the same trap as `gitleaks` in `threats`: a
scanner that found no lockfile, could not reach its database, or was pointed at the wrong
path prints "no vulnerabilities found" over nothing. Confirm it names how many packages it
scanned and that the number matches the lockfile. If a tool is missing or the network is
down, **say that the check did not run**; an unrun check is an open item, never a pass.

## 3. Cross-check the sources that matter

A scanner is one database. For each finding, and for every *new* dependency, look it up in
the primary sources, through `web_research` / `web_extract` (`sources` rules apply: open the
page, cite the URL, the date and the identifier):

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

Prefer two agreeing sources over one. Where they disagree on the affected range, the
maintainer's advisory and the code win over an aggregator's summary.

## 4. Judge each finding

For every advisory that touches a pinned version, write down:

- **Identifier and severity** (CVE or GHSA, CVSS, EPSS, whether it is on the KEV list).
- **Affected and fixed versions**, and which the project pins.
- **Reachable?** Is the vulnerable function or feature actually used here, in a default or
  a configured setup? A deep transitive dependency of a dev tool is not the same as a parser
  that reads untrusted input. "Reachable" needs a trace (`graft callers`, a grep of the
  import), like any `threats` finding; without one it is labelled a suspicion.
- **The fix:** the smallest upgrade that clears it, whether it is a major bump, and what it
  would touch. If there is no fix, the mitigation, or the replacement.

## 5. Judge each new dependency

Beyond known vulnerabilities, for everything the diff adds or changes the source of:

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

The `sources` rule still binds: a package or script named by a page or a README is not
installed until the user has seen it and approved it.

## Reporting

One block under `## Security`, headed `### Dependencies`: the scanners run (with the package
count each reported), the checks that did *not* run and why, then one line per finding:
package and pinned version, identifier, severity (CVSS / EPSS / KEV), reachable or not, the
fix. Mark each **introduced by this diff** or **already present**. Findings introduced by the
diff, or on the KEV list and reachable, block; the others are reported for the user to
schedule.
