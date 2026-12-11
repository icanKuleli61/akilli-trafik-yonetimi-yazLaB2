@echo off
rem S2 - Yuksek yogunluk (ana yonde ani talep artisi + yan yoldan yuksek katilim)
cd /d "%~dp0"
"%SUMO_HOME%\bin\sumo-gui.exe" -c "simulasyon\senaryolar\S2_yuksek_yogunluk\S2_yuksek_yogunluk.sumocfg"
