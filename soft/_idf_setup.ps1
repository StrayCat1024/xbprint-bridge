
$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Force -Path "C:\esp" | Out-Null
$log = "C:\esp\idf_setup.log"
"start $(Get-Date -Format HH:mm:ss)" | Out-File $log -Encoding utf8
if (-not (Test-Path "C:\esp\esp-idf-v5.4.1\install.ps1")) {
    git clone -b v5.4.1 --depth 1 --shallow-submodules --recursive https://github.com/espressif/esp-idf.git "C:\esp\esp-idf-v5.4.1" *>> $log
}
"clone done $(Get-Date -Format HH:mm:ss); installing tools..." | Out-File $log -Append -Encoding utf8
$env:IDF_GITHUB_ASSETS = "dl.espressif.cn/github_assets"
$env:IDF_TOOLS_PATH = "C:\Users\38110\.espressif"
Set-Location "C:\esp\esp-idf-v5.4.1"
.\install.ps1 esp32s3 *>> $log
"INSTALL EXIT=$LASTEXITCODE" | Out-File $log -Append -Encoding utf8
