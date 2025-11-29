@echo off
rem ============================================================================
rem  EUR/USD GBC - Environment Setup Script
rem  Sets required environment variables for Windows
rem ============================================================================

echo Setting Windows-specific environment variables...

rem Force Python to use UTF-8 encoding for all I/O
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

rem Change console code page to UTF-8
chcp 65001

echo Environment set. You can now run your Python scripts.

rem Example of how to run the main script:
rem python main.py
