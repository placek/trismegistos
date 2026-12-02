#!/usr/bin/env bash
# Test the claims in effort/README.md instead of believing them.
#
# Each section prints what it measured, or says plainly that it could not measure it.
# Nothing here changes the machine: it reads flags, logs, nvidia-smi and the two
# servers. Run it with the stack up (`make enable`) and the shim started.
#
#   effort/verify.sh            everything it can reach
#   effort/verify.sh flags      only the pinned-image flag probe (no GPU needed)
set -uo pipefail
cd "$(dirname "$0")/.."

IMAGE=$(cat llama/image.lock)
DOCKER=${DOCKER:-docker}
MODELS=${MODELS:-/srv/data/models}
SHIM=${SHIM:-http://127.0.0.1:8090}
LLAMA=${LLAMA:-http://127.0.0.1:8088}
ONLY=${1:-all}

say() { printf '\n=== %s ===\n' "$1"; }

say "1. does the pinned llama.cpp accept the flags this preset uses"
# An unsupported flag is a server that never starts, so this is the first thing to know.
# The pinned digest is what trismegistos-llama.service runs; --help comes from that image.
# The binary is at /app/llama-server; it is not on PATH in this image.
HELP=$($DOCKER run --rm --entrypoint /app/llama-server "$IMAGE" --help 2>&1) || {
    echo "could not run the image; is $DOCKER available and the digest pulled?"; HELP=""; }
if [ -n "$HELP" ]; then
    for flag in --spec-type --spec-draft-n-max --spec-draft-model --reasoning-effort --reasoning-budget; do
        if grep -q -- "$flag" <<<"$HELP"; then echo "  ok      $flag"; else echo "  MISSING $flag"; fi
    done
    echo "  --- what --spec-type accepts ---"
    grep -A3 -- "--spec-type" <<<"$HELP" | sed 's/^/  /'
fi
[ "$ONLY" = flags ] && exit 0

say "2. the GGUF files, and which of them upstream actually evaluated"
# release-manifest.json: every -mtp file is "evaluated": false with a null KLD. The
# plain IQ3_S is the one with numbers. Both are listed so the A/B is possible.
for f in Swift-1.5-Qwen3.8-27B-GSQ-RCO-IQ3_S-mtp.gguf Swift-1.5-Qwen3.8-27B-GSQ-RCO-IQ3_S.gguf; do
    if [ -f "$MODELS/$f" ]; then
        printf '  present  %-52s %s\n' "$f" "$(du -h --apparent-size "$MODELS/$f" | cut -f1)"
    else
        printf '  ABSENT   %-52s (expected under %s)\n' "$f" "$MODELS"
    fi
done

say "3. VRAM in use right now"
if command -v nvidia-smi >/dev/null; then
    nvidia-smi --query-gpu=memory.used,memory.total,name --format=csv,noheader | sed 's/^/  /'
    echo "  --- what is holding it ---"
    nvidia-smi --query-compute-apps=pid,used_memory,process_name --format=csv,noheader | sed 's/^/  /' \
        || echo "  no compute apps listed"
    echo "  Measured: the orchestrator holds ~13,232 MiB at the full 128k and loaded"
    echo "  with a display on this card using ~896 MiB. Moving the display to the"
    echo "  integrated GPU buys that back -- enough to try q8_0 -- but q4_0 does not"
    echo "  need it."
else
    echo "  nvidia-smi not found"
fi

say "4. context and MTP, from the server's own log"
# This image logs at a level that never prints the "KV self size" lines, so the KV
# figure comes from section 3's nvidia-smi delta, not from here. What the log does
# say is the context it actually initialised and whether the MTP draft context was
# built -- which is the only proof that --spec-type did anything.
# "Unexpected reasoning effort" is excluded on purpose: section 5 provokes exactly
# that exception twice per run, so leaving it in means every verify floods this
# section with its own expected failures and pushes the startup lines out of view.
journalctl --user -u trismegistos-llama.service --since "-24h" --no-pager 2>/dev/null \
    | grep -i -E "n_ctx_slot|common_speculative|load: +(--spec|draft-|/models/)|error|failed" \
    | grep -v "Unexpected reasoning effort" \
    | tail -12 | sed 's/^/  /' || echo "  no journal for trismegistos-llama.service"

say "4b. draft acceptance -- what MTP is actually buying"
# Acceptance x mean accepted length bounds the speedup: at 0.80 and 2.6 the model
# is getting roughly two tokens per target-model forward pass instead of one.
# Only generations of 10+ drafted tokens: a 4-token probe reports acceptance 1.00
# at mean len 3.00, which is arithmetic on no data and makes the real figures look
# unstable next to it.
journalctl --user -u trismegistos-llama.service --since "-24h" --no-pager 2>/dev/null \
    | grep -E "draft acceptance" | grep -E "/ *[0-9]{2,} generated" | tail -6 | sed 's/^/  /' \
    || echo "  none yet: generate something substantial first, then look again"
echo "  Nothing here means MTP is not running. To price it, comment spec-type out"
echo "  of the preset, make llama, and compare section 6's decode column."

say "5. is the effort dial actually reaching the template"
# A wrong level fails the request outright, which is the cheap proof that the template
# is reading the value rather than ignoring it.
probe() {  # probe <level> ; prints the HTTP code and the first of any error
    local level=$1 code body
    body=$(curl -sS -o /tmp/effort-probe.json -w '%{http_code}' "$LLAMA/v1/chat/completions" \
        -H 'Content-Type: application/json' \
        -d "{\"model\":\"orchestrator\",\"max_tokens\":1,\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}],\"chat_template_kwargs\":{\"reasoning_effort\":\"$level\"}}" 2>&1)
    code=$body
    printf '  %-8s HTTP %s  %s\n' "$level" "$code" "$(head -c 160 /tmp/effort-probe.json 2>/dev/null | tr -d '\n')"
}
for level in xhigh medium low high max; do probe "$level"; done
echo "  Expected: xhigh/medium/low succeed; high and max fail (llama.cpp takes them,"
echo "  Qwen's template raises). If high and max also succeed, the template is ignoring"
echo "  the value and the whole dial is a no-op."

say "6. decode speed at medium against xhigh"
# Straight at llama.cpp, so the shim is not inside the measurement.
python3 effort/bench.py medium xhigh
echo "  finish=length means max_tokens cut the answer off: both levels were still"
echo "  reasoning, so that is a speed reading and not a quality comparison. Raise"
echo "  MAX_TOKENS until a level reports finish=stop before judging its output."

say "7. the shim"
# Branch on the code, not on curl's exit: a shim that answers 200 and then never
# closes the body makes curl exit non-zero with a 200 in hand, which is exactly the
# framing bug this section exists to catch.
CODE=$(curl -sS -m 10 -o /dev/null -w '%{http_code}' "$SHIM/v1/models" 2>/dev/null); RC=$?
if [ "$RC" -eq 0 ] && [ "$CODE" = 200 ]; then
    echo "  ok: $SHIM answered $CODE and closed the body"
    echo "  its stderr logs one effort= line per request"
elif [ "$CODE" = 200 ]; then
    echo "  BROKEN: answered 200 but curl gave up (exit $RC) -- the response has no"
    echo "  Content-Length and no chunked framing, so nothing can read it to the end"
else
    echo "  not answering on $SHIM (code=$CODE, curl exit $RC)"
    echo "  start it: make qwen-shim"
fi
