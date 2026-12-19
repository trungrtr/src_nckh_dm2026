Set WshShell = CreateObject("WScript.Shell")
protegeDir = "C:\Users\daoqu\AppData\Local\Protege-5.6.5\Protege-5.6.5"
owlFile = "d:\NCKH_2026\ontology\curriculum_esco_ontology.owl"
javawExe = protegeDir & "\jre\bin\javaw.exe"

args = "-Xmx4G -XX:CompileCommand=exclude,javax/swing/text/GlyphView,getBreakSpot -DentityExpansionLimit=100000000 -Dlogback.configurationFile=conf/logback-win.xml -Dfile.encoding=utf-8 -Dorg.protege.plugin.dir=plugins -Dsun.java2d.d3d=false -Dsun.java2d.noddraw=true -Dsun.net.client.defaultConnectTimeout=500 -Dsun.net.client.defaultReadTimeout=500 -Dprotege.check.for.updates=false -Djava.net.preferIPv4Stack=true -classpath bundles/guava.jar;bundles/logback-classic.jar;bundles/logback-core.jar;bundles/slf4j-api.jar;bundles/glassfish-corba-orb.jar;bundles/org.apache.felix.main.jar;bundles/maven-artifact.jar;bundles/protege-launcher.jar org.protege.osgi.framework.Launcher """ & owlFile & """"

WshShell.CurrentDirectory = protegeDir
WshShell.Run """" & javawExe & """ " & args, 0, False
