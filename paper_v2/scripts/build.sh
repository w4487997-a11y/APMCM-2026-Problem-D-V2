#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd -- "$script_dir/.."

if [[ $# -ne 0 ]]; then
  echo 'Usage: bash scripts/build.sh' >&2
  exit 2
fi

build_dir=build/final
job_name=Dapmcm26312030
for command_name in latexmk xelatex bibtex; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    echo "$command_name was not found on PATH. Add the TeX Live binary directory." >&2
    exit 127
  fi
done

python_command=${PAPER_PYTHON:-python3}
if [[ -z ${PAPER_PYTHON:-} ]] && ! "$python_command" -c 'import pypdf' >/dev/null 2>&1; then
  python_command="${HOME:-}/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
fi
if ! "$python_command" -c 'import pypdf' >/dev/null 2>&1; then
  echo 'PDF validation needs a Python interpreter with pypdf. Set PAPER_PYTHON to that interpreter.' >&2
  exit 2
fi

mkdir -p -- "$build_dir"
latexmk -xelatex -interaction=nonstopmode -file-line-error -halt-on-error \
  -outdir="$build_dir" -jobname="$job_name" main.tex

build_log="$build_dir/$job_name.log"
if [[ ! -s "$build_log" ]]; then
  echo "Missing final LaTeX log: $build_log" >&2
  exit 1
fi
if grep -Ei '(^! |Fatal error|Emergency stop|Undefined control sequence|Warning: (Reference|Citation).*undefined|Warning: There were undefined (references|citations)|headheight is too small)' "$build_log"; then
  echo "Unresolved LaTeX errors, references, or header warnings in $build_log" >&2
  exit 1
fi

"$python_command" scripts/check_pdf.py "$build_dir/$job_name.pdf" --toc "$build_dir/$job_name.toc"
