@echo off
:: Zkaedi Prime - Unattended Headless Packaging Orchestrator
:: Executes the Unreal Automation Tool (UAT) entirely from the command line

SET RUN_UAT="C:\Program Files\Epic Games\UE_5.3\Engine\Build\BatchFiles\RunUAT.bat"
SET PROJECT_PATH="C:\Path\To\Your\Project.uproject"
SET OUTPUT_DIR="C:\temp_ai_gen\packaged_builds"

echo ==========================================================
echo [ZKAEDI PRIME] Commencing Unattended Headless Packaging...
echo Target Project: %PROJECT_PATH%
echo Target Arch: Win64 Shipping
echo ==========================================================

%RUN_UAT% BuildCookRun ^
  -project=%PROJECT_PATH% ^
  -noP4 ^
  -platform=Win64 ^
  -clientconfig=Shipping ^
  -serverconfig=Shipping ^
  -cook ^
  -allmaps ^
  -build ^
  -stage ^
  -pak ^
  -archive ^
  -archivedirectory=%OUTPUT_DIR% ^
  -nocompileeditor ^
  -unattended ^
  -utf8output

echo ==========================================================
echo [ZKAEDI PRIME] Packaging Execution Sequence Completed.
echo Output Directory: %OUTPUT_DIR%
echo ==========================================================
pause
