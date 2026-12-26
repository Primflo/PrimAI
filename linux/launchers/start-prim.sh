#!/usr/bin/env bash
APP="/run/media/prim/Ventoy/AM-Project"
LLAMA="$HOME/AM-Project-runtime/llama.cpp/build/bin/llama-server"
PYTHON="$HOME/.venvs/am-project/bin/python3"
LOCK="$HOME/.cache/prim-app.lock"
mkdir -p "$HOME/.cache"
exec 9>"$LOCK"
flock -n 9 || exit 0
if ! curl -fsS --max-time 2 http://127.0.0.1:8080/health >/dev/null 2>&1; then
    nohup "$LLAMA" -m "$APP/models/Qwen3.5-4B-Q4_K_M.gguf" --mmproj "$APP/models/mmproj-Qwen3.5-4B-BF16.gguf" --host 127.0.0.1 --port 8080 -c 8192 -t 4 -tb 4 -b 512 -ub 128 --parallel 1 --jinja > "$APP/memory/qwen-server.log" 2>&1 < /dev/null 9>&- &
    for i in $(seq 1 120); do
        curl -fsS --max-time 2 http://127.0.0.1:8080/health >/dev/null 2>&1 && break
        sleep 2
    done
fi
curl -fsS --max-time 2 http://127.0.0.1:8080/health >/dev/null 2>&1 || exit 1
exec "$PYTHON" "$APP/app/prim.py"
