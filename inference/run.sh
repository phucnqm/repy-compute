#!/usr/bin/env bash
set -euo pipefail
umask 077
root="$(mktemp -d "$RUNNER_TEMP/compute.XXXXXXXX")"
trap 'rm -rf -- "$root"' EXIT
mkdir "$root"/{models,home,binroot}
if [[ "$1" == route ]]; then
  small=d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668
  curl -q -fsSL --max-time 60 -H 'Accept: application/vnd.docker.distribution.manifest.v2+json' \
    https://registry.ollama.ai/v2/library/qwen2.5-coder/manifests/1.5b-instruct-q4_K_M -o "$root/$small.json"
  echo "$small  $root/$small.json" | sha256sum --check
fi
curl -q -fsSL --max-time 60 -H 'Accept: application/vnd.docker.distribution.manifest.v2+json' \
  https://registry.ollama.ai/v2/library/qwen2.5-coder/manifests/3b-instruct-q4_K_M -o "$root/manifest.json"
echo "f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225  $root/manifest.json" | sha256sum --check
curl -q -fsSL --max-time 300 https://github.com/ollama/ollama/releases/download/v0.40.22/ollama-linux-amd64.tar.zst -o "$root/runtime.zst"
echo "6145ff43ff5238ad5ff4ddec271f45ab87e6f068dd6be8c288b95417e78c4bc2  $root/runtime.zst" | sha256sum --check
tar --zstd -xf "$root/runtime.zst" -C "$root/binroot"
rm "$root/runtime.zst"
cat >"$root/serve" <<'SERVICE'
set -euo pipefail
exe="$HOME/../binroot/bin/ollama"
"$exe" serve >"$HOME/server.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
for i in {1..30}; do
  kill -0 "$pid"
  if curl -q -fs --max-time 2 http://127.0.0.1:11434/api/version; then break; fi
  sleep 1
done
curl -q -fsS --max-time 2 http://127.0.0.1:11434/api/version
if [[ "$1" == pull ]]; then
  timeout 420 "$exe" pull qwen2.5-coder:3b-instruct-q4_K_M
  if [[ "$2" == route ]]; then
    timeout 420 "$exe" pull qwen2.5-coder:1.5b-instruct-q4_K_M
  fi
elif [[ "$1" == route ]]; then
  python3 -m inference.routing "$HOME/.."
else
  python3 -m inference.bench worker "$1" "$HOME/.."
fi
SERVICE
settings=(PATH=/usr/bin:/bin HOME="$root/home" OLLAMA_MODELS="$root/models"
          OLLAMA_HOST=127.0.0.1:11434 OLLAMA_NO_CLOUD=1 OLLAMA_NUM_PARALLEL=1
          OLLAMA_MAX_LOADED_MODELS=1 CUDA_VISIBLE_DEVICES=-1 ROCR_VISIBLE_DEVICES=-1 OLLAMA_VULKAN=0 GGML_VK_VISIBLE_DEVICES=-1 LANG=C.UTF-8)
env -i "${settings[@]}" bash "$root/serve" pull "$1"
sudo unshare --net --fork --kill-child bash -eu -c '
  ip link set lo up
  user=$1
  shift
  exec runuser -u "$user" -- "$@"
' sandbox "$(id -un)" env -i "${settings[@]}" GITHUB_RUN_ID="$GITHUB_RUN_ID" \
    GITHUB_SHA="$GITHUB_SHA" GITHUB_OUTPUT="$root/result" bash "$root/serve" "$1"
if [[ "$1" == route ]]; then
  mkdir "$RUNNER_TEMP/route-report"
  cp "$root/choices.json" "$root/measurements.json" "$RUNNER_TEMP/route-report/"
else
  cat "$root/result" >> "$GITHUB_OUTPUT"
fi
