#!/bin/zsh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
export PATH="$HOME/.juliaup/bin:$HOME/.local/bin:$PATH"

echo "==> Julia $(julia --version) on $(hostname)"
echo "==> Running takeoff cases and writing traces"
julia --startup-file=no "$ROOT/src/run_traces.jl"

PY="$ROOT/.venv/bin/python"
if [[ ! -x "$PY" ]]; then
  echo "==> Creating project-local venv with uv (matplotlib, numpy)"
  uv venv "$ROOT/.venv" --python /usr/bin/python3
  uv pip install --python "$PY" matplotlib numpy
fi
echo "==> Plotting"
"$PY" "$ROOT/src/plot_traces.py"
echo "==> Done"
ls -la "$ROOT/figures"
