@echo off
if not exist "C:\cp" mkdir "C:\cp"
"C:\Program Files\LibreOffice\program\soffice.exe" --norestore "-env:UserInstallation=file:///C:/cp/golden-copy"
