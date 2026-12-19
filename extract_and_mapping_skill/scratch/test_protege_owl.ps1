$jre = "C:\Users\daoqu\AppData\Local\Protege-5.6.5\Protege-5.6.5\jre"
$env:JAVA_HOME = $jre
$env:PATH = "$jre\bin;" + $env:PATH
$owl = "d:\NCKH_2026\ontology\curriculum_esco_ontology.owl"

cd "C:\Users\daoqu\AppData\Local\Protege-5.6.5\Protege-5.6.5"
$p = Start-Process -FilePath ".\Protege.exe" -ArgumentList "`"$owl`"" -PassThru
Start-Sleep -Seconds 5
Write-Output "HasExited: $($p.HasExited)"
if ($p.HasExited) {
    Write-Output "ExitCode: $($p.ExitCode)"
} else {
    Write-Output "Protege.exe loaded ontology! PID: $($p.Id)"
    Stop-Process -Id $p.Id -Force
}
