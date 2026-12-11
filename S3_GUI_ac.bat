@echo off
rem S3 - Kapasite azalmasi (K3 guneybati yaklasimi, Milli Egemenlik Cd. sag serit kapali)
cd /d "%~dp0"
"%SUMO_HOME%\bin\sumo-gui.exe" -c "simulasyon\senaryolar\S3_kapasite_azalmasi\S3_kapasite_azalmasi.sumocfg"
