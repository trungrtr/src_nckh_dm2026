$desktop = [Environment]::GetFolderPath('Desktop')
Get-ChildItem -Path $desktop | Select-Object Name, Extension, Length | Format-Table -AutoSize
