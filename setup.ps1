# Folio FM one-time setup (Windows PowerShell).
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
#
# Usage: powershell -ExecutionPolicy Bypass -File setup.ps1

$ErrorActionPreference = "Stop"

$ENV_NAME = "folio-fm"
$PYTHON_VERSION = "3.12"

# Run from the repo root (this script lives there), so requirements.txt resolves.
Set-Location $PSScriptRoot

# --- locate conda -----------------------------------------------------------
$CONDA = $null
if ($env:CONDA_EXE -and (Test-Path $env:CONDA_EXE)) {
    $CONDA = $env:CONDA_EXE
} elseif (Get-Command conda -ErrorAction SilentlyContinue) {
    $CONDA = (Get-Command conda).Source
} else {
    $candidates = @(
        "$env:USERPROFILE\miniconda3\Scripts\conda.exe",
        "$env:USERPROFILE\anaconda3\Scripts\conda.exe",
        "$env:USERPROFILE\miniconda\Scripts\conda.exe",
        "$env:ProgramData\miniconda3\Scripts\conda.exe",
        "$env:ProgramData\anaconda3\Scripts\conda.exe",
        "C:\miniconda3\Scripts\conda.exe",
        "C:\anaconda3\Scripts\conda.exe",
        "C:\ProgramData\miniconda3\Scripts\conda.exe",
        "C:\ProgramData\anaconda3\Scripts\conda.exe"
    )
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            $CONDA = $candidate
            break
        }
    }
}
if (-not $CONDA) {
    Write-Error "ERROR: conda not found on PATH or in the usual install locations."
    Write-Error "Install Miniconda first: https://docs.conda.io/en/latest/miniconda.html"
    exit 1
}
$condaVersion = & $CONDA --version
Write-Host "Using conda: $CONDA ($condaVersion)"

# --- create the env if it does not exist yet (idempotent) -------------------
$envList = & $CONDA env list | ForEach-Object { ($_ -split '\s+')[0] }
if ($envList -contains $ENV_NAME) {
    Write-Host "Conda env '$ENV_NAME' already exists; reusing it."
} else {
    Write-Host "Creating conda env '$ENV_NAME' with Python $PYTHON_VERSION ..."
    & $CONDA create -n $ENV_NAME "python=$PYTHON_VERSION" -y
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

$CONDA_BASE = & $CONDA info --base
$ENV_DIR = Join-Path $CONDA_BASE "envs\$ENV_NAME"
$ENV_PYTHON = Join-Path $ENV_DIR "python.exe"
$ENV_PIP = Join-Path $ENV_DIR "Scripts\pip.exe"

$pyVersion = & $ENV_PYTHON --version 2>&1
Write-Host "Env interpreter: $ENV_PYTHON ($pyVersion)"

# --- install the requirements with the env's pip ------------------------------
Write-Host "Installing requirements.txt into '$ENV_NAME' ..."
& $ENV_PIP install -r requirements.txt
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# --- pre-download the Kokoro weights so the app makes no runtime fetch --------
Write-Host "Pre-downloading Kokoro TTS weights (hexgrad/Kokoro-82M) ..."
& $ENV_PYTHON -c "from huggingface_hub import snapshot_download; snapshot_download('hexgrad/Kokoro-82M')"
if ($LASTEXITCODE -ne 0) {
    Write-Warning "Weight pre-download failed; Kokoro will fetch them on first use."
}

# --- optional tooling warning (non-fatal) -----------------------------------
foreach ($tool in @("espeak-ng", "ffmpeg")) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        Write-Warning "'$tool' not found on PATH; on Windows install it with: winget install $tool  (or see README for manual/choco instructions)"
    }
}

Write-Host ""
Write-Host "Setup complete. Start Folio FM with:"
Write-Host ""
Write-Host "    conda activate $ENV_NAME"
Write-Host "    python app.py"
Write-Host ""
Write-Host "Then open http://127.0.0.1:8765"
Write-Host "(Equivalent without activating: $ENV_PYTHON app.py)"
