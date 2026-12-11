@echo off
rem S1 - Normal trafik (baz senaryo)
cd /d "%~dp0"
"%SUMO_HOME%\bin\sumo-gui.exe" -c "simulasyon\senaryolar\S1_normal\S1_normal.sumocfg"
