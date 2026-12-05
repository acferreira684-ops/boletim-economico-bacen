@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   BOLETIM ECONOMICO DIARIO (FONTES 100%% ABERTAS - BACEN)
echo ============================================================
echo.
python gerar_boletim.py --abrir
if errorlevel 1 (
    echo.
    echo [ERRO] Nao foi possivel gerar o boletim. Confira a mensagem acima.
    pause
)
