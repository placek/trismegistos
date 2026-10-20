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
    echo "  A display server here means fit-target=1024 has no room: move the monitor to the iGPU."
else
    echo "  nvidia-smi not found"
fi

say "4. the real KV cache size, from the server's own startup log"
# The preset's arithmetic says 2.42 GB at 128k q4_0. This is the figure that settles it.
journalctl --user -u trismegistos-llama.service --since "-24h" --no-pager 2>/dev/null \
    | grep -i -E "KV self size|n_ctx|kv cache|draft|nextn|mtp" | tail -25 | sed 's/^/  /' \
    || echo "  no journal for trismegistos-llama.service"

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
# Same prompt, same server, one variable. Through llama.cpp directly, so the shim is
# not in the measurement.
bench() {
    local level=$1 out
    out=$(curl -sS "$LLAMA/v1/chat/completions" -H 'Content-Type: application/json' \
        -d "{\"model\":\"orchestrator\",\"max_tokens\":512,\"messages\":[{\"role\":\"user\",\"content\":\"Write a Python function that merges two sorted lists, then explain why it is O(n+m).\"}],\"chat_template_kwargs\":{\"reasoning_effort\":\"$level\"}}")
    python3 -c '
import json,sys
try: d = json.load(sys.stdin)
except ValueError: print("  '"$level"'    unparseable response"); raise SystemExit
t = d.get("timings") or {}
u = d.get("usage") or {}
print(f"  '"$level"'    {u.get(\"completion_tokens\",\"?\")} tok  "
      f"{t.get(\"predicted_per_second\",float(\"nan\")):.1f} tok/s decode  "
      f"{t.get(\"prompt_per_second\",float(\"nan\")):.1f} tok/s prefill")
' <<<"$out"
}
for level in medium xhigh; do bench "$level"; done
echo "  MTP's claim is decode speed, so compare the decode column against a run with"
echo "  spec-type commented out of the preset. Same level, same prompt, one variable."

say "7. the shim"
if curl -sS -m 3 -o /dev/null -w '  %{http_code}\n' "$SHIM/v1/models" 2>/dev/null; then
    echo "  shim answered; its stderr (journal or terminal) logs one effort= line per request"
else
    echo "  shim not answering on $SHIM -- start it: EFFORT=auto python effort/server.py"
fi
