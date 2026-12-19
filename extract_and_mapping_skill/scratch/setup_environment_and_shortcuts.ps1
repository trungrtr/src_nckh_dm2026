$jrePath = "C:\Users\daoqu\AppData\Local\Protege-5.6.5\Protege-5.6.5\jre"
$jreBin = "$jrePath\bin"
$protegeDir = "C:\Users\daoqu\AppData\Local\Protege-5.6.5\Protege-5.6.5"
$protegeExe = "$protegeDir\Protege.exe"
$owlPath = "d:\NCKH_2026\ontology\curriculum_esco_ontology.owl"

# 1. Set JAVA_HOME permanently for User
[Environment]::SetEnvironmentVariable("JAVA_HOME", $jrePath, "User")
Write-Output "Set User JAVA_HOME: $jrePath"

# 2. Add jre\bin to User PATH if not already present
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($userPath -notlike "*$jreBin*") {
    $newUserPath = "$jreBin;$userPath"
    [Environment]::SetEnvironmentVariable("Path", $newUserPath, "User")
    Write-Output "Added $jreBin to User Path"
} else {
    Write-Output "User Path already contains $jreBin"
}

# 3. Create / Update Desktop Shortcuts
$desktop = [Environment]::GetFolderPath('Desktop')
$shell = New-Object -ComObject WScript.Shell

# Shortcut 1: Mo Ontology truc tiep
$sc1Path = Join-Path $desktop "Mo_Ontology_Protege.lnk"
$sc1 = $shell.CreateShortcut($sc1Path)
$sc1.TargetPath = $protegeExe
$sc1.Arguments = "`"$owlPath`""
$sc1.WorkingDirectory = $protegeDir
$sc1.IconLocation = "$protegeExe,0"
$sc1.Description = "Mo Ban the Ontology CTDT va ESCO voi Stanford Protege"
$sc1.Save()
Write-Output "Created shortcut: $sc1Path"

# Shortcut 2: Protege 5.6.5
$sc2Path = Join-Path $desktop "Protege 5.6.5.lnk"
$sc2 = $shell.CreateShortcut($sc2Path)
$sc2.TargetPath = $protegeExe
$sc2.Arguments = ""
$sc2.WorkingDirectory = $protegeDir
$sc2.IconLocation = "$protegeExe,0"
$sc2.Description = "Stanford Protege 5.6.5"
$sc2.Save()
Write-Output "Created shortcut: $sc2Path"
