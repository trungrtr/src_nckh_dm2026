$desktop = [Environment]::GetFolderPath('Desktop')
$shell = New-Object -ComObject WScript.Shell
$sc = $shell.CreateShortcut("$desktop\Protege 5.6.5.lnk")
Write-Output "Length: $($sc.Arguments.Length)"
Write-Output "Arguments: $($sc.Arguments)"
