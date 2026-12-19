#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ "$#" == 2 ]] || exit 2
root="$(mktemp -d "$RUNNER_TEMP/compute.XXXXXXXX")"
trap 'rm -rf -- "$root"' EXIT
mkdir "$root"/{models,home,binroot}
case "$1" in
  coder3) family=qwen2.5-coder; tag=3b-instruct-q4_K_M; pin=f72c60cabf6237b07f6e632b2c48d533cef25eda2efbd34bed21c5e9c01e6225 ;;
  gemma4) family=gemma3; tag=4b-it-q4_K_M; pin=68ceab7e468a ;;
  qwen7) family=qwen2.5; tag=7b-instruct-q4_K_M; pin=845dbda0ea48 ;;
  *) exit 2 ;;
esac
arch="$2"
case "$arch:$(uname -m)" in
  amd64:x86_64|arm64:aarch64) ;;
  *) exit 2 ;;
esac
curl -q -fsSL --max-time 60 -H 'Accept: application/vnd.docker.distribution.manifest.v2+json' \
  "https://registry.ollama.ai/v2/library/$family/manifests/$tag" -o "$root/manifest.json"
actual="$(sha256sum "$root/manifest.json" | cut -d' ' -f1)"
[[ "$actual" == "$pin"* ]] || exit 1
curl -q -fsSL --max-time 60 https://api.github.com/repos/ollama/ollama/releases/tags/v0.40.22 -o "$root/release.json"
python3 - "$root" "$arch" <<'PY'
import json,pathlib,re,sys
root,arch=pathlib.Path(sys.argv[1]),sys.argv[2]
r=json.loads((root/"release.json").read_text())
assert r["tag_name"]=="v0.40.22"
asset,=[a for a in r["assets"] if a["name"]==f"ollama-linux-{arch}.tar.zst"]
d=asset["digest"]
assert re.fullmatch("sha256:[0-9a-f]{64}",d)
if arch=="amd64": assert d=="sha256:6145ff43ff5238ad5ff4ddec271f45ab87e6f068dd6be8c288b95417e78c4bc2"
(root/"runtime.sha256").write_text(d[7:]+"\n")
PY
curl -q -fsSL --max-time 360 "https://github.com/ollama/ollama/releases/download/v0.40.22/ollama-linux-$arch.tar.zst" -o "$root/runtime.zst"
echo "$(cat "$root/runtime.sha256")  $root/runtime.zst" | sha256sum --check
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
  timeout 480 "$exe" pull "$MODEL_NAME"
else
  timeout 200 python3 -m creative_bench.bench "$1" "$HOME/.." "$PWD/result.json"
fi
SERVICE
settings=(MODEL_NAME="$family:$tag" PATH=/usr/bin:/bin HOME="$root/home" OLLAMA_MODELS="$root/models"
          OLLAMA_HOST=127.0.0.1:11434 OLLAMA_NO_CLOUD=1 OLLAMA_NUM_PARALLEL=1
          OLLAMA_MAX_LOADED_MODELS=1 CUDA_VISIBLE_DEVICES=-1 ROCR_VISIBLE_DEVICES=-1 OLLAMA_VULKAN=0 GGML_VK_VISIBLE_DEVICES=-1 LANG=C.UTF-8)
env -i "${settings[@]}" bash "$root/serve" pull "$1"
sudo unshare --net --fork --kill-child bash -eu -c '
  ip link set lo up
  user=$1
  shift
  exec runuser -u "$user" -- "$@"
' sandbox "$(id -un)" env -i "${settings[@]}" GITHUB_RUN_ID="$GITHUB_RUN_ID" \
    GITHUB_SHA="$GITHUB_SHA" bash "$root/serve" "$1"
