$desktop = [Environment]::GetFolderPath('Desktop')
Write-Output "Desktop folder: $desktop"
$shell = New-Object -ComObject WScript.Shell
Get-ChildItem -Path $desktop -Filter "*protege*" | ForEach-Object {
    Write-Output "File: $($_.Name)"
    $sc = $shell.CreateShortcut($_.FullName)
    Write-Output "  TargetPath: $($sc.TargetPath)"
    Write-Output "  Arguments: $($sc.Arguments)"
    Write-Output "  WorkingDir: $($sc.WorkingDirectory)"
}
Get-ChildItem -Path $desktop -Filter "*ontology*" | ForEach-Object {
    Write-Output "File: $($_.Name)"
    $sc = $shell.CreateShortcut($_.FullName)
    Write-Output "  TargetPath: $($sc.TargetPath)"
    Write-Output "  Arguments: $($sc.Arguments)"
    Write-Output "  WorkingDir: $($sc.WorkingDirectory)"
}
