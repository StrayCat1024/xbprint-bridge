$ErrorActionPreference = 'Continue'
$env:IDF_TOOLS_PATH = "C:/Users/38110/.espressif"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
Set-Location "C:/esp/esp-idf-v5.4.1"
. ./export.ps1 *> "C:/esp/export2.log"
$proj = "C:/Users/38110/Desktop/xb_handoff/firmware/pcl_usb_bridge"
Set-Location $proj
idf.py build *> "C:/esp/build2.log"
"BUILD EXIT=$LASTEXITCODE" | Out-File "C:/esp/build2.log" -Append -Encoding utf8