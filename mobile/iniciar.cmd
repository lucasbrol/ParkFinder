@echo off
rem Inicia o servidor do Expo para abrir o ParkFinder no Expo Go.
rem Usa o Node padrao do fnm (funciona mesmo sem configurar o perfil do PowerShell).
rem Antes, suba a API na raiz do repositorio: docker compose up -d
cd /d "%~dp0"
fnm exec --using=default npx.cmd expo start %*
