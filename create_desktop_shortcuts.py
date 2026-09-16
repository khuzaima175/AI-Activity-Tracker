"""Creates convenient shortcuts directly on the user's Windows Desktop."""

import os
from pathlib import Path
import subprocess
import sys

# Safe console reconfigure
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def create_desktop_shortcuts():
    user_profile = os.environ.get("USERPROFILE")
    desktop = Path(user_profile) / "Desktop" if user_profile else None
    if not desktop or not desktop.exists():
        print("[Error] Could not locate Windows Desktop directory.")
        return False

    project_dir = Path(__file__).resolve().parent
    status_bat = project_dir / "status.bat"
    audit_bat = project_dir / "audit_now.bat"
    web_bat = project_dir / "start_web.bat"

    shortcuts = [
        ("Web Dashboard.lnk", web_bat, "Open the Silent AI Daily Auditor interactive web dashboard"),
        ("Daily Tracker Status.lnk", status_bat, "View your real-time daily tracked activity in terminal"),
        ("Send Daily Audit to Email.lnk", audit_bat, "Trigger Gemini daily audit and send report to email"),
    ]

    for name, target, desc in shortcuts:
        lnk_path = desktop / name
        ps_cmd = f"""
        $WshShell = New-Object -ComObject WScript.Shell
        $Shortcut = $WshShell.CreateShortcut('{str(lnk_path)}')
        $Shortcut.TargetPath = '{str(target)}'
        $Shortcut.WorkingDirectory = '{str(project_dir)}'
        $Shortcut.Description = '{desc}'
        $Shortcut.Save()
        """
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True)
        print(f"✅ Created Desktop shortcut: {name}")

    print("\nYou now have convenient shortcuts right on your Windows Desktop!")
    return True


if __name__ == "__main__":
    create_desktop_shortcuts()
