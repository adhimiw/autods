@echo off
REM DigiSF AutoDS - Push to GitHub Script
REM Run this script from your local machine to push to GitHub

echo ============================================================
echo Pushing DigiSF AutoDS to GitHub
echo ============================================================

REM Navigate to the project directory
cd /d "%~dp0"

REM Check if git is installed
where git >nul 2>&1
if errorlevel 1 (
    echo ERROR: Git is not installed. Please install Git first.
    echo Download from: https://git-scm.com/download/win
    pause
    exit /b 1
)

REM Initialize git if not already initialized
if not exist ".git" (
    echo Initializing git repository...
    git init
    git add -A
    git commit -m "Initial commit: DigiSF AutoDS - Autonomous Data Science Agent

Features:
- Multi-model LLM support (Qwen via Baseten, Mistral)
- Autonomous data science pipeline (EDA, ML, DL models)
- Retro mainframe web interface with FastAPI
- WebSocket real-time streaming
- RAG-powered chatbot with ChromaDB
- LLM Council for hypothesis generation
- MCP server support (Word documents, filesystem, etc.)
- File upload and dataset management
- Comprehensive analysis and reporting"
    echo.
)

REM Add remote if not exists
git remote -v | findstr /c:"origin" >nul
if errorlevel 1 (
    echo Adding GitHub remote...
    git remote add origin https://github.com/adhimiw/autods.git
)

echo.
echo Configuring git user...
git config user.name "adhimiw"
git config user.email "adhithanraja6@gmail.com"

echo.
echo ============================================================
echo READY TO PUSH TO GITHUB
echo ============================================================
echo.
echo The following changes will be pushed:
echo   Remote: https://github.com/adhimiw/autods.git
echo   Branch: master (or main)
echo.
echo You will be prompted for your GitHub credentials.
echo If you have 2FA enabled, use a Personal Access Token as password.
echo.
echo To avoid entering credentials each time:
echo   1. Generate a Personal Access Token at:
echo      https://github.com/settings/tokens
echo   2. Use the token as your password when prompted
echo   3. Or set up SSH keys: https://docs.github.com/en/authentication/connecting-to-github-with-ssh
echo.
echo ============================================================

echo.
echo Push command: git push -u origin master
echo.
pause

REM Push to GitHub
git push -u origin master

echo.
if errorlevel 0 (
    echo ============================================================
    echo ✅ SUCCESS! Project pushed to GitHub!
    echo ============================================================
    echo.
    echo Your project is now available at:
    echo https://github.com/adhimiw/autods
    echo.
) else (
    echo ============================================================
    echo ⚠️  Push failed. Check the error messages above.
    echo ============================================================
)

pause
