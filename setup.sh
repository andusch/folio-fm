#!/usr/bin/env bash
# Folio FM one-time setup.
#
# Creates a dedicated conda env "folio-fm" on Python 3.12 and installs
# requirements.txt into it with that env's own pip. Idempotent: safe to
# re-run; an existing env is reused and pip re-checks the requirements.
#
# Why an env on Python 3.12: kokoro==0.7.8 requires misaki>=0.7.8, and every
# misaki >= 0.7.5 declares Requires-Python <3.13, so requirements.txt has no
# installable build on Python 3.13+ (e.g. conda base 3.14). kokoro also
# pins numpy==1.26.4, which ships cp312 wheels but no cp313+ wheels. Python
# 3.12 is therefore the newest interpreter that can install the requirements;
# 3.9-3.12 all work, and a system python3 in that range needs no env at all.
set -euo pipefail

ENV_NAME="folio-fm"
PYTHON_VERSION="3.12"

# Run from the repo root (this script lives there), so requirements.txt resolves.
cd "$(dirname "$0")"

# --- locate conda -----------------------------------------------------------
CONDA=""
if [ -n "${CONDA_EXE:-}" ] && [ -x "${CONDA_EXE:-}" ]; then
    CONDA="${CONDA_EXE}"
elif command -v conda >/dev/null 2>&1; then
    CONDA="$(command -v conda)"
else
    for candidate in \
        /opt/homebrew/bin/conda \
        /usr/local/bin/conda \
        /opt/miniconda3/bin/conda \
        /opt/anaconda3/bin/conda \
        "$HOME/miniconda3/bin/conda" \
        "$HOME/anaconda3/bin/conda" \
        "$HOME/opt/miniconda3/bin/conda" \
        "$HOME/miniconda/bin/conda" \
        /usr/bin/conda \
        /usr/local/bin/conda
    do
        if [ -x "$candidate" ]; then
            CONDA="$candidate"
            break
        fi
    done
fi
if [ -z "$CONDA" ]; then
    echo "ERROR: conda not found on PATH or in the usual install locations." >&2
    echo "Install Miniconda first: https://docs.conda.io/en/latest/miniconda.html" >&2
    exit 1
fi
echo "Using conda: $CONDA ($("$CONDA" --version))"

# --- create the env if it does not exist yet (idempotent) -------------------
if "$CONDA" env list | awk '{print $1}' | grep -x "$ENV_NAME" > /dev/null; then
    echo "Conda env '$ENV_NAME' already exists; reusing it."
else
    echo "Creating conda env '$ENV_NAME' with Python $PYTHON_VERSION ..."
    "$CONDA" create -n "$ENV_NAME" "python=$PYTHON_VERSION" -y
fi

CONDA_BASE="$("$CONDA" info --base)"
ENV_DIR="$CONDA_BASE/envs/$ENV_NAME"
ENV_PYTHON="$ENV_DIR/bin/python"
ENV_PIP="$ENV_DIR/bin/pip"

echo "Env interpreter: $ENV_PYTHON ($("$ENV_PYTHON" --version 2>&1))"

# --- install the requirements with the env's pip ------------------------------
echo "Installing requirements.txt into '$ENV_NAME' ..."
"$ENV_PIP" install -r requirements.txt

# --- pre-download the Kokoro weights so the app makes no runtime fetch --------
echo "Pre-downloading Kokoro TTS weights (hexgrad/Kokoro-82M) ..."
"$ENV_PYTHON" -c "from huggingface_hub import snapshot_download; snapshot_download('hexgrad/Kokoro-82M')" \
  || echo "WARNING: weight pre-download failed; Kokoro will fetch them on first use." >&2

# --- optional tooling warning (non-fatal) -----------------------------------
OS="$(uname -s)"
case "$OS" in
    Darwin)
        for tool in espeak-ng ffmpeg; do
            if ! command -v "$tool" >/dev/null 2>&1; then
                echo "WARNING: '$tool' not found on PATH; on macOS run: brew install espeak-ng ffmpeg" >&2
            fi
        done
        ;;
    Linux)
        # Detect package manager for distro-appropriate install hints.
        if command -v apt-get >/dev/null 2>&1; then
            PKG_HINT="sudo apt install espeak-ng ffmpeg"
        elif command -v dnf >/dev/null 2>&1; then
            PKG_HINT="sudo dnf install espeak-ng ffmpeg"
        elif command -v pacman >/dev/null 2>&1; then
            PKG_HINT="sudo pacman -S espeak-ng ffmpeg"
        elif command -v zypper >/dev/null 2>&1; then
            PKG_HINT="sudo zypper install espeak-ng ffmpeg"
        else
            PKG_HINT="install espeak-ng and ffmpeg via your distro's package manager"
        fi
        for tool in espeak-ng ffmpeg; do
            if ! command -v "$tool" >/dev/null 2>&1; then
                echo "WARNING: '$tool' not found on PATH; on Linux run: $PKG_HINT" >&2
            fi
        done
        ;;
esac

echo
echo "Setup complete. Start Folio FM with:"
echo
echo "    conda activate $ENV_NAME"
echo "    python3 app.py"
echo
echo "Then open http://127.0.0.1:8765"
echo "(Equivalent without activating: $ENV_PYTHON app.py)"
