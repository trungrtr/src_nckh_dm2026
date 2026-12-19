param(
    [string]$Settings = 'settings/gcn_test_data.exp',
    [string]$Dataset = 'data/Test_Data',
    [string]$PreparedDataset = '.runtime/datasets/Test_Data'
)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $pythonExe = Join-Path $PSScriptRoot '.runtime/python/python.exe'
    if (-not (Test-Path $pythonExe)) {
        throw 'Project Python is missing: .runtime/python/python.exe'
    }
    New-Item -ItemType Directory -Force models, logs, .runtime/theano | Out-Null
    $env:THEANO_FLAGS = 'blas.ldflags=,cxx=,base_compiledir=' + (Join-Path $PSScriptRoot '.runtime/theano')
    $env:TF_CPP_MIN_LOG_LEVEL = '2'
    $env:PYTHONIOENCODING = 'utf-8'
    & $pythonExe -u code/train.py --settings $Settings --dataset $Dataset --prepared-dataset $PreparedDataset
    if ($LASTEXITCODE -ne 0) { throw "Training failed (exit code $LASTEXITCODE)." }
}
finally {
    Pop-Location
}
