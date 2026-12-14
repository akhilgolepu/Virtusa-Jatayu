# Source before running anything that uses faster-whisper on GPU:
#   conda activate ml && source scripts/env.sh
# CTranslate2 wheels need CUDA 12 cuBLAS and cuDNN 9 (torch 2.11+cu128 installs both as nvidia-*-cu12 wheels).
# Also puts the tools of scripts/setup_tools.sh (ffmpeg, node) first on PATH, when they are installed.
_SP=$(python -c "import site; print(site.getsitepackages()[0])")
export LD_LIBRARY_PATH="$_SP/nvidia/cublas/lib:$_SP/nvidia/cudnn/lib:$_SP/nvidia/cu13/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
unset _SP
if [[ -d "$HOME/.local/share/jatayu-tools/bin" ]]; then
  export PATH="$HOME/.local/share/jatayu-tools/bin:$PATH"  # ffmpeg, ffprobe, node, npm, npx only
fi
