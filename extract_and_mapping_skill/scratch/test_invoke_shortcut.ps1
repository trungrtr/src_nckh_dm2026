$desktop = [Environment]::GetFolderPath('Desktop')
$lnk = Join-Path $desktop "Mo_Ontology_Protege.lnk"
Write-Output "Invoking shortcut: $lnk"

# Use Start-Process with the lnk
Start-Process -FilePath $lnk

Start-Sleep -Seconds 5
$procs = Get-Process java*, *protege* -ErrorAction SilentlyContinue
Write-Output "Running processes:"
$procs | Select-Object Id, ProcessName, CPU, WorkingSet64
