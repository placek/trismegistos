---
title: A path unit cannot watch a card being plugged in
type: finding
status: confirmed
updated: 2026-12-18
tags: [systemd, corpus, recorder, udisks, inotify]
---

# A path unit cannot watch a card being plugged in

`PathExists=/run/media/placek/RECORDER/RECORD` looks like the obvious trigger for "the voice
recorder was plugged in". It fails twice over, and both failures were measured on
2026-12-18 while building [intake/01](../issues/intake/01-the-corpus-and-its-pipeline.md).

## It sleeps through the event

A systemd path unit watches with inotify, on the deepest ancestor of the path that exists.
What makes the card's contents appear is a **mount**, and a filesystem appearing at a mount
point delivers no inotify event for what is inside it. The unit stayed `active (waiting)`
with the card plugged in and `RECORD/` plainly there — and fired within a second of
`systemctl --user restart`, which re-evaluates the condition instead of waiting for an
event. That is the whole proof: the condition was true, the event never came.

Visibility is **not** the cause, which was worth ruling out: `systemd-run --user … ls
/run/media/placek/RECORDER/RECORD` resolves fine, so the user manager's mount namespace sees
udisks' mounts.

## Once it fires, it loops

`PathExists=` re-triggers as soon as the triggered unit goes inactive, and the path is still
there after a successful run. One real plug-in became five runs in one second:

```
09:27:38  Finished … (45.8 s wall, 11 min 35 s CPU, 1.2 G peak, one record written)
09:27:39  Starting …   ×5
09:27:39  Start request repeated too quickly
09:27:39  Failed with result 'start-limit-hit'
```

The work was done and the unit ended `failed`, which is the worst of both: a real failure
state over a run that succeeded.

## What replaced it

`trismegistos-corpus.timer`: `OnBootSec=2min`, `OnUnitInactiveSec=2min`. A poll has neither
edge, and the two properties that make polling cheap here were already true — the script
exits in milliseconds when nothing is mounted, and the record's path is derived from the
recording's own start time, so a second look at the same card writes nothing twice.

The event-driven shape that would work is a **system**-level unit on the device
(`dev-disk-by\x2duuid-001F\x2dCF21.device`) or a udev rule, both of which need root and live
outside this repo. Two minutes of latency on a card the operator plugs in and walks away from
is not worth that.
