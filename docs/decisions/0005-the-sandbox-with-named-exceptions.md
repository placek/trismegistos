---
title: The sandbox, with named exceptions
type: decision
status: accepted
updated: 2026-12-14
supersedes: 0004-the-terminal-runs-on-the-host.md
tags: [sandbox, terminal, security, git]
---

# 0005 The sandbox, with named exceptions

`terminal.backend` is `docker` again. The projects tree is still the only writable mount;
beside it the container gets a read-only slice of the operator's home, the two agent
sockets that let it commit and push as them, and the host's network namespace. The docker
socket stays out, and that single refusal is what keeps the word "sandbox" honest.

## Context

[0004](0004-the-terminal-runs-on-the-host.md) moved the terminal to the host and argued
the isolation was thin: the agent ran as the host user on a read-write mount of every
checkout with the network on, so it could already rewrite anything that mattered.

The observation behind it was right and the diagnosis was wrong. What made the sandbox
unusable was never the isolation — it was that **one bind mount is the whole world**:

- **No keys, so no git.** Commits here are signed (`commit.gpgsign=true`, `tag.gpgsign`
  too) and pushes go over ssh. Neither credential was reachable, so the agent could not
  commit or push at all — the "głupi git" that broke every session.
- **Nothing from the operator's home.** A task about a file in `~/Downloads` or
  `~/Documents` could not see it.
- **No reach to a running service.** `placek/buddy` serves on `localhost:8700` and
  `:8702`; from inside a bridge network `localhost` is the container.

0004's own Alternatives section considered widening the mounts and rejected it: *"a sandbox
that mounts everything is not a sandbox"*. True, and not the proposal. The exceptions below
are named, individually justified, and mostly read-only.

## Decision

`backend: docker`, with exactly these exceptions:

| Exception | Buys | Cost |
|---|---|---|
| `~/Downloads`, `~/Documents` read-only | Work on files the operator put there | Those two trees are readable |
| `~/.config/git/config` read-only | Identity: name, email, `user.signingkey`, `commit.gpgsign` | Git identity is visible |
| `~/.gnupg/pubring.kbx`, `trustdb.gpg` read-only | gpg knows the key | Public material only |
| `S.gpg-agent` socket | Signed commits as the operator | Use of the signing key |
| `S.gpg-agent.ssh` socket | `git push`, and `ssh` to verify a host | Use of the auth key |
| `~/.ssh/known_hosts` read-only | Push does not fail host verification | Known-hosts list is readable |
| `--network=host` | Verifying a service the operator started, at the `localhost` its own config names | Reach to **every** service on this host |

**`/var/run/docker.sock` is refused, and it is the whole reason this is a sandbox.** A
container that can run `docker compose up` is root on the host in a sandbox's clothes. The
scope was settled with the operator accordingly: **they start services and flash hardware;
the agent only verifies.** The serial devices `placek/w65c02sxb` wants
(`/dev/ttyUSB0`, `/dev/ttyUSB1`) are deliberately not passed — `--device` for an unplugged
board fails the container start outright, so a standing entry would break every session
whenever the board is out of its socket.

### Why agent forwarding is safe here and would not be elsewhere

Forwarding a gpg-agent socket normally grants **use and export** — gpg-agent has an export
operation, so a hostile process inside the container can walk off with the key. That is not
true on this machine, and the reason is the hardware, not the configuration:

```
sec#  rsa4096/0x84958051223BF9D6 [C]   # '#': the primary secret is not on this machine
ssb>  rsa4096/0x28D17527E92093C9 [S]   # '>': on an OpenPGP card, serial D2760001...19784308
ssb>  rsa4096/0xC9ADBD2287A0D484 [E]
ssb>  rsa4096/0xAA09E85872E77755 [A]
```

All three subkeys live on a token and the primary is offline. `--export-secret-keys` from
inside the container returns a card **stub**, not key material: the private keys cannot
leave the card, so forwarding grants use and only use. The same card and the same agent
serve ssh (`enable-ssh-support`), so push is covered by the same argument.

**This argument does not survive a software key.** If the signing key is ever moved off the
card, the gpg-agent mount becomes an export channel and this decision has to be reopened.

## Alternatives considered

- **Stay on the host** (0004's position). Works, and gives up the boundary entirely for
  problems that turned out to be seven mounts.
- **Mount `~/.ssh` and `~/.gnupg` wholesale.** Simpler to write and strictly worse: the
  private material becomes reachable by path, and a read-only `~/.gnupg` also breaks the
  agent, which needs to write its own sockets.
- **Switch git to ssh signing** (`gpg.format = ssh`). Attractive before the card was
  found — ssh-agent has no export operation at all. Moot once the key turned out to be
  hardware-backed, and it would have changed the signature format on every future commit.
- **`--add-host=host.docker.internal:host-gateway` instead of host networking.** Keeps the
  container's own namespace, and requires editing each project's config away from
  `localhost` to be testable. Rejected for being the tail wagging the dog.
- **Per-project profiles** (a separate Hermes profile per posture). Already how
  `hermes -p buddy` works and the right answer if a project genuinely needs the docker
  socket. Not needed once verification replaced orchestration as the agent's job.

## Consequences

- **The signing key is usable by the agent and not stealable from it.** The strongest
  property here, and it is the card's doing.
- **Host networking is the widest exception.** The container reaches the llama router, the
  effort shim, the gateway — anything listening on this host. Narrower than the docker
  socket, wider than everything else on the list.
- **The cwd clamp in `bin/trismegistos.in` is load-bearing again.** Measured: a session
  launched from `~/.config/home-manager` put the agent in `/root`, silently. 0004 removed
  the clamp for good reason on the host backend; the test that pins it is now conditional
  on the backend rather than absolute.
- **Decision 0002's premises are restored.** The scratch root is again on both sides of a
  mount, and the container's `/tmp` is again `noexec` and long-lived — the two facts 0004
  struck out. The amendment there is withdrawn.
- **`make check` follows the backend.** It is back to proving the image, the sandbox's
  graft and the sandbox's `ruff`/`pyright`/`gitleaks`, rather than the host's. The host
  checkers installed under 0004 stay in the login environment; they are now redundant
  rather than wrong.
- **The exceptions are host-specific.** `/home/placek`, uid 1000, `/home/pn` and
  `/run/user/1000` are written out. The repo already hardcodes `/srv/data/projects`, so
  this is the existing bargain rather than a new one — but a second operator forks all of
  it.
- **`/home/pn`, not `/home/placek`, inside the container.** OpenSSH resolves `~` through
  `getpwuid()`, not `$HOME`, and uid 1000 in this image is `pn`. Mounting the operator's
  own home path left `ssh-keygen -F github.com` finding nothing while the file sat there
  readable — a push that failed on a host key the mounted file contained. One home for
  every tool; the image is the only thing that can invalidate it.
