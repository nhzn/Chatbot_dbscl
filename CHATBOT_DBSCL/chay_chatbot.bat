@echo off
chcp 65001 > nul
echo ======================================================================
echo    KHOI DONG CHATBOT DU LICH DONG BANG SONG CUU LONG (LANGCHAIN RAG)
echo ======================================================================
if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
    echo Dang kiem tra / khoi dong Ollama Local LLM...
    start "" /B "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" serve >nul 2>&1
    timeout /t 2 /nobreak >nul
)
echo Dang khoi dong may chu giao dien Web Streamlit...
echo Vui long cho trong giay lat, trinh duyet se tu dong mo len.
echo.
streamlit run app.py
pause
