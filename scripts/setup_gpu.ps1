# Setup YOLOv8 training environment on a GPU machine (Windows).
# Usage:
#   powershell -ExecutionPolicy Bypass -File scripts\setup_gpu.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\setup_gpu.ps1 -UseMirror
#
# -UseMirror : download CUDA torch from SJTU mirror (faster in China)

param(
    [switch]$UseMirror,
    [string]$CudaTag = "cu121"
)

$ErrorActionPreference = "Stop"

function Write-Step($msg) { Write-Host "`n=== $msg ===" -ForegroundColor Cyan }
function Write-Ok($msg)   { Write-Host "[OK]   $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "[WARN] $msg" -ForegroundColor Yellow }
function Write-Err($msg)  { Write-Host "[FAIL] $msg" -ForegroundColor Red }

Write-Step "1/5 Check Python"
$pyVersion = python --version 2>&1
Write-Host $pyVersion
if ($LASTEXITCODE -ne 0) {
    Write-Err "Python not found in PATH. Install Python 3.10+ first."
    exit 1
}
Write-Ok "Python available"

Write-Step "2/5 Check NVIDIA GPU"
$smi = nvidia-smi 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Err "nvidia-smi not found. No NVIDIA GPU driver detected."
    Write-Host "This machine cannot train on GPU. Run on CPU instead."
    exit 2
}
$smi | Select-Object -First 12
Write-Ok "NVIDIA driver found"

Write-Step "3/5 Install PyTorch ($CudaTag)"
if ($UseMirror) {
    Write-Host "Source: SJTU mirror"
    python -m pip install "torch==2.5.1+$CudaTag" "torchvision==0.20.1+$CudaTag" "torchaudio==2.5.1+$CudaTag" `
        --index-url https://mirror.sjtu.edu.cn/pytorch-wheels/$CudaTag/ `
        --extra-index-url https://mirrors.aliyun.com/pypi/simple/ `
        --default-timeout 600
} else {
    Write-Host "Source: official pytorch index (switch to -UseMirror if too slow)"
    python -m pip install "torch==2.5.1+$CudaTag" "torchvision==0.20.1+$CudaTag" "torchaudio==2.5.1+$CudaTag" `
        --index-url https://download.pytorch.org/whl/$CudaTag `
        --extra-index-url https://mirrors.aliyun.com/pypi/simple/ `
        --default-timeout 600
}
if ($LASTEXITCODE -ne 0) {
    Write-Err "PyTorch install failed. Retry with: .\scripts\setup_gpu.ps1 -UseMirror"
    exit 3
}
Write-Ok "PyTorch installed"

Write-Step "4/5 Install ultralytics and requirements"
python -m pip install ultralytics -i https://mirrors.aliyun.com/pypi/simple/
if (Test-Path "requirements.txt") {
    python -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/
}
if ($LASTEXITCODE -ne 0) {
    Write-Err "ultralytics install failed"
    exit 4
}
Write-Ok "ultralytics installed"

Write-Step "5/5 Verify environment"
python scripts\check_env.py
if ($LASTEXITCODE -ne 0) {
    Write-Warn "check_env.py reported problems, review the output above"
}

Write-Host "`nSetup finished." -ForegroundColor Green
