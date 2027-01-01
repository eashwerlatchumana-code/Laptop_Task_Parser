' Starts the FastAPI backend on port 8000 without a console window.
' To run it at login, put a shortcut to this file in the Windows Startup
' folder (Win+R -> shell:startup).

Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

projectDir = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
pythonw = projectDir & "\.venv\Scripts\pythonw.exe"
If Not fso.FileExists(pythonw) Then pythonw = "pythonw.exe"

shell.CurrentDirectory = projectDir
shell.Run """" & pythonw & """ -m uvicorn app.main:app --port 8000", 0, False
