@echo off
title Mo Stanford Protege 5.6.5 - Xem Ontology Graph NCKH
chcp 65001 >nul

set "PROTEGE_DIR=C:\Users\daoqu\AppData\Local\Protege-5.6.5\Protege-5.6.5"
set "ONTOLOGY_FILE=d:\NCKH_2026\ontology\curriculum_esco_ontology.owl"

echo ==============================================================================
echo       KHỞI ĐỘNG STANFORD PROTÉGÉ 5.6.5 - XEM ONTOLOGY GRAPH (NCKH 2026)
echo ==============================================================================
echo.
echo [1] Đang dọn dẹp các tiến trình Protege cũ bị treo (nếu có)...
taskkill /F /IM Protege.exe /IM javaw.exe >nul 2>&1
timeout /t 1 >nul

echo [2] Kiểm tra tệp ontology:
if not exist "%ONTOLOGY_FILE%" (
    echo [LỖI] Không tìm thấy tệp: %ONTOLOGY_FILE%
    pause
    exit /b 1
)
echo     - Tệp ontology hợp lệ: %ONTOLOGY_FILE%

echo.
echo [3] Đang khởi chạy Stanford Protégé...
cd /d "%PROTEGE_DIR%"
start "" "%PROTEGE_DIR%\Protege.exe" "%ONTOLOGY_FILE%"

echo.
echo ==============================================================================
echo [OK] ĐÃ MỞ PROTÉGÉ THÀNH CÔNG!
echo ==============================================================================
echo.
echo HƯỚNG DẪN XEM GRAPH (ĐỒ THỊ NODE VÀ QUAN HỆ) TRÊN PROTÉGÉ:
echo.
echo  Bước 1: Trên thanh tab ngang phía trên, bấm vào tab "OntoGraf".
echo          (Nếu chưa thấy tab này, vào Menu Window -> Tabs -> tích chọn OntoGraf).
echo.
echo  Bước 2: Ở cột bên trái của OntoGraf (Asserted class hierarchy):
echo          - Nhấp đúp vào Class muốn xem (ví dụ: Course, Skill, Lesson,...).
echo          - Node đó sẽ xuất hiện trên màn hình đồ thị bên phải.
echo.
echo  Bước 3: Xem quan hệ và các node liên kết:
echo          - Nhấp chuột phải (Right-click) vào Node -> chọn "Expand"
echo            (hoặc bấm đúp vào Node) để bung ra các node và quan hệ (teachesSkill,
echo            requiresSkill, hasPrerequisite,...).
echo          - Dùng các nút căn chỉnh: Spring Layout, Radial Layout, Hierarchical Layout.
echo.
echo ==============================================================================
echo Cửa sổ này sẽ tự động đóng sau 10 giây...
timeout /t 10 >nul
exit
