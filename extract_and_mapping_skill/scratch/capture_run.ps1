$protegeDir = "C:\Users\daoqu\AppData\Local\Protege-5.6.5\Protege-5.6.5"
$owl = "d:\NCKH_2026\ontology\curriculum_esco_ontology.owl"
$outFile = "d:\NCKH_2026\src\extract_and_mapping_skill\scratch\protege_out.txt"
$errFile = "d:\NCKH_2026\src\extract_and_mapping_skill\scratch\protege_err.txt"

# Run cmd /c run.bat with output redirection
$proc = Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$protegeDir\run.bat`" `"$owl`"" -WorkingDirectory $protegeDir -RedirectStandardOutput $outFile -RedirectStandardError $errFile -PassThru -NoNewWindow

Wait-Process -Id $proc.Id -Timeout 15 -ErrorAction SilentlyContinue

Write-Output "cmd exited: $($proc.HasExited)"
