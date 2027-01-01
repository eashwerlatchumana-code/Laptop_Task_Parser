' Starts the FastAPI backend on port 8000 with no visible console window.
' To run it at login, put a shortcut to this file in the Windows Startup
' folder (Win+R -> shell:startup).

Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

projectDir = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
python = projectDir & "\.venv\Scripts\python.exe"
If Not fso.FileExists(python) Then python = "python.exe"

shell.CurrentDirectory = projectDir

' python.exe (not pythonw.exe): uvicorn's CLI fails when stdout is None.
' The console window is hidden by the 0 window style; output goes to backend.log.
q = Chr(34)
cmd = q & python & q & " -m uvicorn app.main:app --port 8000 > backend.log 2>&1"
shell.Run "cmd /c " & q & cmd & q, 0, False
