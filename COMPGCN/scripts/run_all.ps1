param(
    [string]$dataset_dir = "../dataset"
)

$scripts = @(
    "step1_validate.py",
    "step2_clean.py",
    "step3_feature_eng.py",
    "step4_build_graph.py",
    "step5_data_split.py",
    "step6_train.py",
    "step7_evaluate.py",
    "step8_case_study.py"
)

foreach ($script in $scripts) {
    Write-Host "=========================================="
    Write-Host "Running $script..."
    Write-Host "=========================================="
    if ($script -eq "step1_validate.py") {
        python $script $dataset_dir
    } else {
        python $script
    }
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Error: $script failed with exit code $LASTEXITCODE"
        exit $LASTEXITCODE
    }
}
Write-Host "All scripts completed successfully!"
