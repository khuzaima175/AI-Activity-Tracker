' The Silent AI Daily Auditor — Windowless Silent Launcher
' Runs main.py via pythonw.exe with 0 console popups, 0 flashing windows.

Dim FSO, WshShell, scriptDir, mainScript, cmd

Set FSO = CreateObject("Scripting.FileSystemObject")
Set WshShell = CreateObject("WScript.Shell")

' Dynamically locate main.py in this script's directory
scriptDir = FSO.GetParentFolderName(WScript.ScriptFullName)
mainScript = scriptDir & "\main.py"

' Set working directory to project root
WshShell.CurrentDirectory = scriptDir

' Locate pythonw executable: check .venv first, then LocalAppData, then system PATH
Dim pythonwPath
pythonwPath = scriptDir & "\.venv\Scripts\pythonw.exe"
If Not FSO.FileExists(pythonwPath) Then
    pythonwPath = WshShell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python313\pythonw.exe"
    If Not FSO.FileExists(pythonwPath) Then
        pythonwPath = "pythonw.exe"
    End If
End If

' Launch completely hidden (window style 0, do not wait)
cmd = """" & pythonwPath & """ """ & mainScript & """"
WshShell.Run cmd, 0, False
