import subprocess

res = subprocess.run(["cmd.exe", "/c", r"d:\NCKH_2026\src\extract_and_mapping_skill\Mo_Ontology_Voi_Protege.bat"], capture_output=True, text=True)
print("Return code:", res.returncode)
print("Stdout:", res.stdout)
print("Stderr:", res.stderr)
