import os
import win32com.client # if available, or python script to check files
try:
    import win32com.client
    shell = win32com.client.Dispatch("WScript.Shell")
    import winreg
    # find Desktop path
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
    desktop_val, _ = winreg.QueryValueEx(key, "Desktop")
    desktop_path = os.path.expandvars(desktop_val)
    print("Desktop path:", desktop_path)
    for f in os.listdir(desktop_path):
        if "protege" in f.lower() or "ontology" in f.lower():
            p = os.path.join(desktop_path, f)
            print("Found file:", f)
            if f.endswith(".lnk"):
                sc = shell.CreateShortcut(p)
                print("  TargetPath:", sc.TargetPath)
                print("  Arguments:", sc.Arguments)
                print("  WorkingDir:", sc.WorkingDirectory)
except Exception as e:
    print("Error:", e)
