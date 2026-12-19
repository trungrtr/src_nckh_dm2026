$jre = "C:\Users\daoqu\AppData\Local\Protege-5.6.5\Protege-5.6.5\jre"
$env:JAVA_HOME = $jre
$env:PATH = "$jre\bin;" + $env:PATH

cd "C:\Users\daoqu\AppData\Local\Protege-5.6.5\Protege-5.6.5"
$p = Start-Process -FilePath ".\Protege.exe" -PassThru
Start-Sleep -Seconds 3
Write-Output "HasExited: $($p.HasExited)"
if ($p.HasExited) {
    Write-Output "ExitCode: $($p.ExitCode)"
} else {
    Write-Output "Protege.exe is running! PID: $($p.Id)"
    Stop-Process -Id $p.Id -Force
}
