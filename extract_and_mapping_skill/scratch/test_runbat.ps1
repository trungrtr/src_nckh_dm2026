$protegeDir = "C:\Users\daoqu\AppData\Local\Protege-5.6.5\Protege-5.6.5"
$owl = "d:\NCKH_2026\ontology\curriculum_esco_ontology.owl"

$p = Start-Process -FilePath "$protegeDir\run.bat" -ArgumentList "`"$owl`"" -WorkingDirectory $protegeDir -PassThru
Start-Sleep -Seconds 5
Write-Output "HasExited: $($p.HasExited)"
if ($p.HasExited) {
    Write-Output "ExitCode: $($p.ExitCode)"
} else {
    Write-Output "PID: $($p.Id) is running successfully!"
}
$jps = Get-Process -Name java* -ErrorAction SilentlyContinue
Write-Output "Java processes:"
$jps | Select-Object Id, ProcessName, CPU, WorkingSet64
