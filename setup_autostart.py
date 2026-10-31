"""Setup and toggle Windows Autostart for The Silent AI Daily Auditor.

Can install or remove:
1. Windows Startup Folder shortcut (shell:startup)
2. Windows Task Scheduler task (at logon)
"""

import argparse
import os
from pathlib import Path
import subprocess
import sys

# Ensure Windows console supports UTF-8
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def get_startup_folder() -> Path:
    """Resolve Windows shell:startup folder path."""
    appdata = os.getenv("APPDATA")
    if not appdata:
        raise EnvironmentError("APPDATA environment variable not found.")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def install_startup_shortcut(project_dir: Path):
    """Create shortcut in Windows shell:startup pointing to launch_tracker.vbs."""
    startup_dir = get_startup_folder()
    vbs_path = project_dir / "launch_tracker.vbs"
    shortcut_path = startup_dir / "SilentAIDailyAuditor.lnk"

    if not vbs_path.exists():
        print(f"[Error] {vbs_path} does not exist.")
        return False

    # Create shortcut using PowerShell WScript.Shell and ensure it is enabled in Windows StartupApproved registry
    ps_cmd = f"""
    $WshShell = New-Object -ComObject WScript.Shell
    $Shortcut = $WshShell.CreateShortcut('{str(shortcut_path)}')
    $Shortcut.TargetPath = 'wscript.exe'
    $Shortcut.Arguments = '"{str(vbs_path)}"'
    $Shortcut.WorkingDirectory = '{str(project_dir)}'
    $Shortcut.Description = 'The Silent AI Daily Auditor'
    $Shortcut.Save()
    $regPath = 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\StartupApproved\\StartupFolder'
    if (Test-Path $regPath) {{
        Set-ItemProperty -Path $regPath -Name 'SilentAIDailyAuditor.lnk' -Value ([byte[]](2,0,0,0,0,0,0,0,0,0,0,0)) -ErrorAction SilentlyContinue
    }}
    """
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
    if res.returncode == 0:
        print(f"✅ Autostart shortcut successfully created in:")
        print(f"   {shortcut_path}")
        print(f"   The tracker will launch invisibly every time you log into Windows.")
        
        # Start immediately so user does not need to log off or restart
        try:
            wscript = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "wscript.exe")
            subprocess.Popen([wscript, str(vbs_path)], cwd=str(project_dir))
            print(f"🚀 Tracker process launched right now in the background!")
            print(f"   You can inspect your live tracking stats with: python main.py --status")
        except Exception as e:
            print(f"[Notice] Tracker will start on your next Windows login, or you can run: python main.py")
        return True
    else:
        print(f"[Error] Failed to create shortcut: {res.stderr}")
        return False


def remove_startup_shortcut():
    """Remove shortcut from Windows shell:startup and stop active background process."""
    startup_dir = get_startup_folder()
    shortcut_path = startup_dir / "SilentAIDailyAuditor.lnk"
    if shortcut_path.exists():
        try:
            shortcut_path.unlink()
            print(f"✅ Removed autostart shortcut: {shortcut_path}")
        except Exception as e:
            print(f"[Error] Failed to remove shortcut: {e}")
    else:
        print(f"Shortcut was not present in Startup folder.")

    # Stop active python background instance
    try:
        ps_kill = "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*main.py*' -and $_.Name -like '*python*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_kill], capture_output=True)
        print("🛑 Stopped active background tracker processes.")
    except Exception:
        pass
    return True


def main():
    parser = argparse.ArgumentParser(description="Manage autostart for Silent AI Daily Auditor")
    parser.add_argument("--remove", action="store_true", help="Remove tracker from Windows startup")
    args = parser.parse_args()

    project_dir = Path(__file__).resolve().parent

    if args.remove:
        remove_startup_shortcut()
    else:
        install_startup_shortcut(project_dir)


if __name__ == "__main__":
    main()
