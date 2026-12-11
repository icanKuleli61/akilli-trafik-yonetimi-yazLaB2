@echo off
cd /d "%~dp0"
echo.
echo  SUMO-GUI - senaryo ve gorunum secimi
echo.
echo   1) S1 - Normal trafik (baz senaryo)
echo   2) S2 - Yuksek yogunluk (ana yonde ani talep artisi + yan yoldan yuksek katilim)
echo   3) S3 - Kapasite azalmasi (K3 guneybati yaklasimi, Milli Egemenlik Cd. sag serit kapali)
choice /c 123 /n /m "Senaryo [1-3]: "
set SEN=%errorlevel%
echo.
echo   1) Uc kavsak birlikte (koridor)
echo   2) K1 yakin cekim
echo   3) K2 yakin cekim
echo   4) K3 yakin cekim
choice /c 1234 /n /m "Gorunum [1-4]: "
set GOR=%errorlevel%
if %SEN%==1 set CFG=simulasyon\senaryolar\S1_normal\S1_normal.sumocfg
if %SEN%==2 set CFG=simulasyon\senaryolar\S2_yuksek_yogunluk\S2_yuksek_yogunluk.sumocfg
if %SEN%==3 set CFG=simulasyon\senaryolar\S3_kapasite_azalmasi\S3_kapasite_azalmasi.sumocfg
set GUI=simulasyon\gorunum\gui_ayarlari.xml
if %GOR%==2 set GUI=simulasyon\gorunum\gui_ayarlari_K1_yakin.xml
if %GOR%==3 set GUI=simulasyon\gorunum\gui_ayarlari_K2_yakin.xml
if %GOR%==4 set GUI=simulasyon\gorunum\gui_ayarlari_K3_yakin.xml
"%SUMO_HOME%\bin\sumo-gui.exe" -c "%CFG%" --gui-settings-file "%GUI%"
