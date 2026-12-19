import subprocess
import time

print("Launching Mo_Ontology.vbs via wscript...")
subprocess.run(["wscript.exe", r"d:\NCKH_2026\src\extract_and_mapping_skill\Mo_Ontology.vbs"])

print("Waiting 5 seconds...")
time.sleep(5)

out = subprocess.check_output(["tasklist", "/fi", "imagename eq java*"], text=True)
print(out)
