Unicode true
RequestExecutionLevel user
Name "ArchMentor AI"
!ifdef GEMINI
OutFile "..\ArchMentor-AI-Gemini-Setup.exe"
!else
OutFile "..\ArchMentor-AI-Setup.exe"
!endif
InstallDir "$LOCALAPPDATA\ArchMentor AI"
SetCompressor zlib
!include "MUI2.nsh"
!include "x64.nsh"
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION Launch
!define MUI_FINISHPAGE_RUN_TEXT "Открыть ArchMentor AI"
!ifdef GEMINI
!define MUI_FINISHPAGE_TEXT "При первом запуске введите отдельный код активации. Для анализа фото отправляются в Google Gemini. Нужен интернет. Оставьте окно сервера открытым."
!else
!define MUI_FINISHPAGE_TEXT "При первом запуске создаётся локальная база. Сайт откроется автоматически. Оставьте окно сервера открытым во время работы."
!endif
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Russian"
Function Launch
 SetOutPath "$INSTDIR"
 Exec '"$INSTDIR\python\python.exe" -B "$INSTDIR\start.py"'
FunctionEnd
!macro CheckRunning
 System::Call 'kernel32::OpenMutexW(i 0x100000, i 0, w "Local\ArchMentorAI_Servers") p.r0'
 StrCmp $0 0 done
 MessageBox MB_OK "Сначала закройте окно сервера ArchMentor AI." /SD IDOK
 Abort
 done:
!macroend
Function .onInit
 ${IfNot} ${RunningX64}
   MessageBox MB_OK "Требуется 64-разрядная Windows."
   Abort
 ${EndIf}
 !insertmacro CheckRunning
FunctionEnd
Function un.onInit
 !insertmacro CheckRunning
FunctionEnd
Section
 SetOutPath "$INSTDIR"
 File "${STAGE}\*.dll"
 File "${STAGE}\node.exe"
 File "${STAGE}\NODE-LICENSE.txt"
 File "start.py"
!ifdef GEMINI
 File "${STAGE}\gemini.bin"
 File "${STAGE}\studies.json"
 SetOutPath "$INSTDIR\apps\api"
 File "gemini_access.py"
!else
 Delete "$INSTDIR\gemini.bin"
 Delete "$INSTDIR\studies.json"
 Delete "$INSTDIR\activation.dpapi"
!endif
 SetOutPath "$INSTDIR\python"
 File /r /x "__pycache__" /x ".lock" /x "*.pyc" /x "bin" "${STAGE}\python\*.*"
 SetOutPath "$INSTDIR\web"
 File /r /x ".env*" "${STAGE}\web\*.*"
 SetOutPath "$INSTDIR\apps\api"
 File "${STAGE}\apps\api\*.py"
 File "${STAGE}\apps\api\alembic.ini"
 SetOutPath "$INSTDIR\apps\api\migrations"
 File /r /x "__pycache__" "${STAGE}\apps\api\migrations\*.py"
 SetOutPath "$INSTDIR\apps\api\prompts"
 File "${STAGE}\apps\api\prompts\*.md"
 SetOutPath "$INSTDIR\dataset\rubrics"
 File "${STAGE}\dataset\rubrics\*.yaml"
 SetOverwrite off
 SetOutPath "$INSTDIR\dataset"
 File "${STAGE}\dataset\metadata.json"
 SetOutPath "$INSTDIR\dataset\items"
 File /r "${STAGE}\dataset\items\study.jpg"
 SetOverwrite on
 SetOutPath "$INSTDIR"
 WriteUninstaller "$INSTDIR\Uninstall.exe"
 IfSilent done
 CreateShortcut "$DESKTOP\ArchMentor AI.lnk" "$INSTDIR\python\python.exe" '-B "$INSTDIR\start.py"'
 CreateShortcut "$SMPROGRAMS\ArchMentor AI.lnk" "$INSTDIR\python\python.exe" '-B "$INSTDIR\start.py"'
 CreateShortcut "$SMPROGRAMS\ArchMentor AI - настройки.lnk" "$SYSDIR\notepad.exe" '"$INSTDIR\.env"'
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ArchMentorAI" "DisplayName" "ArchMentor AI"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ArchMentorAI" "UninstallString" '"$INSTDIR\Uninstall.exe"'
 done:
SectionEnd
Section "Uninstall"
 Delete "$DESKTOP\ArchMentor AI.lnk"
 Delete "$SMPROGRAMS\ArchMentor AI.lnk"
 Delete "$SMPROGRAMS\ArchMentor AI - настройки.lnk"
 DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ArchMentorAI"
 RMDir /r "$INSTDIR\python"
 RMDir /r "$INSTDIR\web"
 RMDir /r "$INSTDIR\apps\api\migrations"
 RMDir /r "$INSTDIR\apps\api\prompts"
 Delete "$INSTDIR\apps\api\*.py"
 Delete "$INSTDIR\apps\api\alembic.ini"
 Delete "$INSTDIR\node.exe"
 Delete "$INSTDIR\NODE-LICENSE.txt"
 Delete "$INSTDIR\start.py"
 Delete "$INSTDIR\gemini.bin"
 Delete "$INSTDIR\studies.json"
 Delete "$INSTDIR\activation.dpapi"
 Delete "$INSTDIR\activation.new"
 Delete "$INSTDIR\running.port"
 Delete "$INSTDIR\startup.log"
 Delete "$INSTDIR\msvcp140*.dll"
 Delete "$INSTDIR\vcruntime140*.dll"
 Delete "$INSTDIR\concrt140.dll"
 Delete "$INSTDIR\Uninstall.exe"
SectionEnd
