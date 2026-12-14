#!/usr/bin/env bash
# One command for the tools outside Python that the suite, the demo pre-flight and the dry runs need:
#   ffmpeg (decoding imported recordings), node + Playwright + its Chromium (the scripted dry runs, headless).
# Installed once, permanently, in ~/.local/share/jatayu-tools (no sudo, no apt): a conda-forge prefix with ffmpeg, alsa-lib
# and node, and a Playwright folder with its Chromium. The versions are the "# tool:" lines of requirements.lock, and the
# demo pre-flight (./start_demo.sh) fails if what is installed differs from them. scripts/env.sh puts the tools on PATH.
#   bash scripts/setup_tools.sh          install (does nothing for a part that is already there at the locked version)
set -euo pipefail
cd "$(dirname "$0")/.."
T="$HOME/.local/share/jatayu-tools"
tool() { sed -n "s/^# tool: $1==\([^ ]*\).*/\1/p" requirements.lock; }
FFMPEG=$(tool ffmpeg); NODE=$(tool node); PLAYWRIGHT=$(tool playwright); CHROMIUM=$(tool chromium)
[[ -n "$FFMPEG" && -n "$NODE" && -n "$PLAYWRIGHT" && -n "$CHROMIUM" ]] || { echo "requirements.lock has no '# tool:' lines"; exit 1; }
eval "$(conda shell.bash hook)"
if [[ ! -x "$T/conda/bin/ffmpeg" ]] || ! compgen -G "$T/conda/conda-meta/ffmpeg-$FFMPEG-*.json" > /dev/null \
   || [[ "$("$T/conda/bin/node" -v 2>/dev/null)" != "v$NODE" ]]; then
  rm -rf "$T/conda"
  # conda-forge only: no channel that needs its terms of service accepted
  conda create -y -q -p "$T/conda" -c conda-forge --override-channels "ffmpeg=$FFMPEG" alsa-lib "nodejs=$NODE"
fi
mkdir -p "$T/bin" "$T/pw/lib"
for x in ffmpeg ffprobe node npm npx; do ln -sf "$T/conda/bin/$x" "$T/bin/$x"; done  # only these go on PATH (scripts/env.sh)
cp -L "$T/conda/lib/libasound.so.2" "$T/pw/lib/"  # the one library Chromium needs that WSL Ubuntu lacks; given to Chromium only
cd "$T/pw"
[[ -f package.json ]] || echo '{"private": true}' > package.json
if [[ "$(sed -n 's/.*"version": "\(.*\)".*/\1/p' node_modules/playwright/package.json 2>/dev/null | head -1)" != "$PLAYWRIGHT" ]]; then
  "$T/conda/bin/npm" install --no-audit --no-fund --save-exact "playwright@$PLAYWRIGHT"
fi
PLAYWRIGHT_BROWSERS_PATH="$T/pw/browsers" "$T/conda/bin/node" node_modules/playwright/cli.js install chromium
[[ -d "$T/pw/browsers/chromium-$CHROMIUM" ]] || { echo "Playwright $PLAYWRIGHT did not install Chromium $CHROMIUM"; exit 1; }
echo "tools in $T: ffmpeg $FFMPEG, node $NODE, Playwright $PLAYWRIGHT, Chromium $CHROMIUM"
