$protegeDir = "C:\Users\daoqu\AppData\Local\Protege-5.6.5\Protege-5.6.5"
$javaw = "$protegeDir\jre\bin\javaw.exe"
$owl = "d:\NCKH_2026\ontology\curriculum_esco_ontology.owl"
$args = "-XX:CompileCommand=exclude,javax/swing/text/GlyphView,getBreakSpot -DentityExpansionLimit=100000000 -Dlogback.configurationFile=conf/logback-win.xml -Dfile.encoding=utf-8 -Dorg.protege.plugin.dir=plugins -classpath bundles/guava.jar;bundles/logback-classic.jar;bundles/logback-core.jar;bundles/slf4j-api.jar;bundles/glassfish-corba-orb.jar;bundles/org.apache.felix.main.jar;bundles/maven-artifact.jar;bundles/protege-launcher.jar org.protege.osgi.framework.Launcher `"$owl`""

$p = Start-Process -FilePath $javaw -ArgumentList $args -WorkingDirectory $protegeDir -PassThru
Start-Sleep -Seconds 3
Write-Output "HasExited: $($p.HasExited)"
if ($p.HasExited) {
    Write-Output "ExitCode: $($p.ExitCode)"
} else {
    Write-Output "Still running with PID: $($p.Id)"
}
