$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path $PSScriptRoot -Parent)
py -3.11 -m unittest discover -s tests -v
sentrux check .
sentrux gate .
