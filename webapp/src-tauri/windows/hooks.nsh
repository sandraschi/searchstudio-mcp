; Kill UI + backend before install/uninstall (backend locks resources/*.exe).
!macro KillSearchStudioProcesses
  DetailPrint "Stopping SearchStudio processes..."
  ExecWait 'taskkill /F /IM searchstudio-mcp-backend.exe /T' $0
  ExecWait 'taskkill /F /IM searchstudio.exe /T' $0
  !if "${INSTALLMODE}" == "currentUser"
    nsis_tauri_utils::KillProcessCurrentUser "searchstudio-mcp-backend.exe"
    Pop $0
    nsis_tauri_utils::KillProcessCurrentUser "searchstudio.exe"
    Pop $0
  !else
    nsis_tauri_utils::KillProcess "searchstudio-mcp-backend.exe"
    Pop $0
    nsis_tauri_utils::KillProcess "searchstudio.exe"
    Pop $0
  !endif
  Sleep 2000
!macroend

!macro NSIS_HOOK_PREINSTALL
  !insertmacro KillSearchStudioProcesses
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  !insertmacro KillSearchStudioProcesses
!macroend
