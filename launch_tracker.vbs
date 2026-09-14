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

' Locate pythonw executable: check .venv first, then LocalAppData (Python 3.10-3.14), then system PATH
Dim pythonwPath
pythonwPath = scriptDir & "\.venv\Scripts\pythonw.exe"
If Not FSO.FileExists(pythonwPath) Then
    Dim localAppData, versions, v, candidate
    localAppData = WshShell.ExpandEnvironmentStrings("%LOCALAPPDATA%")
    versions = Array("Python314", "Python313", "Python312", "Python311", "Python310")
    pythonwPath = "pythonw.exe"
    For Each v In versions
        candidate = localAppData & "\Programs\Python\" & v & "\pythonw.exe"
        If FSO.FileExists(candidate) Then
            pythonwPath = candidate
            Exit For
        End If
    Next
End If

' Launch completely hidden (window style 0, do not wait)
cmd = """" & pythonwPath & """ """ & mainScript & """"
WshShell.Run cmd, 0, False
