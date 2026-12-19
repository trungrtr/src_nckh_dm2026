@echo off
title Stanford Protege 5.6.5 - NCKH 2026
chcp 65001 >nul

set "PROTEGE_DIR=C:\Users\daoqu\AppData\Local\Protege-5.6.5\Protege-5.6.5"
set "ONTOLOGY_FILE=d:\NCKH_2026\ontology\curriculum_esco_ontology.owl"

echo ========================================================
echo   KHỞI ĐỘNG STANFORD PROTÉGÉ 5.6.5 (BẢN THỂ HỌC NCKH)
echo ========================================================
echo [1] Đang nạp tệp ontology:
echo     %ONTOLOGY_FILE%
echo.

echo [0] Đang đóng các tiến trình Protege cũ còn chạy ngầm (nếu có)...
taskkill /F /IM Protege.exe /IM javaw.exe >nul 2>&1
timeout /t 1 >nul

cd /d "%PROTEGE_DIR%"

start "" "%PROTEGE_DIR%\Protege.exe" "%ONTOLOGY_FILE%"

echo [OK] Đã mở Protégé thành công trên màn hình!
echo Cửa sổ này sẽ tự động đóng sau 3 giây...
timeout /t 3 >nul
exit
