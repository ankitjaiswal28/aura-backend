@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0.."
echo === AURA database setup ===

REM 1. Read DATABASE_URL from .env  (postgresql://user:pass@host:port/db)
if not exist .env (echo [ERROR] .env not found. Run scripts\setup.bat first. & exit /b 1)
set URL=
for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
  if "%%A"=="DATABASE_URL" set URL=%%B
)
if not defined URL (echo [ERROR] DATABASE_URL missing in .env & exit /b 1)
for /f "tokens=2,3,4,5,6 delims=:@/" %%a in ("%URL%") do (
  set DBUSER=%%a
  set PGPASSWORD=%%b
  set DBHOST=%%c
  set DBPORT=%%d
  set DBNAME=%%e
)
echo Target: !DBUSER!@!DBHOST!:!DBPORT!/!DBNAME!

REM 2. Find psql
set PSQL=
where psql >nul 2>&1 && set PSQL=psql
if not defined PSQL (
  for /d %%D in ("C:\Program Files\PostgreSQL\*") do if exist "%%D\bin\psql.exe" set PSQL=%%D\bin\psql.exe
)
if not defined PSQL (
  echo [ERROR] psql not found. Install PostgreSQL or add its bin folder to PATH.
  exit /b 1
)
echo Using psql: !PSQL!

REM 3. Check server login
"!PSQL!" -h !DBHOST! -p !DBPORT! -U !DBUSER! -d postgres -tAc "SELECT 1" >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Cannot log in to PostgreSQL as !DBUSER!. Is the service running and the password correct?
  exit /b 1
)
echo Login OK.

REM 4. Create database if missing
set EXISTS=
for /f %%X in ('call "!PSQL!" -h !DBHOST! -p !DBPORT! -U !DBUSER! -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='!DBNAME!'"') do set EXISTS=%%X
if "!EXISTS!"=="1" (
  echo Database !DBNAME! already exists.
) else (
  "!PSQL!" -h !DBHOST! -p !DBPORT! -U !DBUSER! -d postgres -c "CREATE DATABASE !DBNAME!" || (echo [ERROR] create failed & exit /b 1)
  echo Database !DBNAME! created.
)

REM 5. Show result
"!PSQL!" -h !DBHOST! -p !DBPORT! -U !DBUSER! -d !DBNAME! -tAc "SELECT 'Connected to '||current_database()||' on '||split_part(version(),',',1)"
echo.
echo === Done. Next: run the Liquibase migration in db\ ===
endlocal
