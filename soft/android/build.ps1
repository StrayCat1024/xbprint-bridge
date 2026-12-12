$ErrorActionPreference = 'Continue'
$sdk = "C:\Users\38110\AppData\Local\Android\Sdk"
$bt  = "$sdk\build-tools\36.1.0"
$jar = "$sdk\platforms\android-36\android.jar"
$proj = $PSScriptRoot
Set-Location $proj
function Fail($m) { Write-Host "FAILED: $m"; exit 1 }

Remove-Item -Recurse -Force build -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path build\gen, build\classes, build\dex | Out-Null

& "$bt\aapt2.exe" compile --dir res -o build\res.zip 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { Fail "aapt2 compile" }

& "$bt\aapt2.exe" link -o build\base.apk -I $jar --manifest AndroidManifest.xml -R build\res.zip --java build\gen -A assets --auto-add-overlay 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { Fail "aapt2 link" }

$srcs = @(Get-ChildItem -Recurse -Filter *.java -Path src, build\gen | ForEach-Object { $_.FullName })
& javac -source 8 -target 8 -encoding UTF-8 -bootclasspath $jar -d build\classes $srcs 2>&1 | Out-String | Write-Host
if ($LASTEXITCODE -ne 0) { Fail "javac" }

& jar cf build\classes.jar -C build\classes . 2>&1 | Out-Null
& "$bt\d8.bat" --min-api 26 --lib $jar --output build\dex build\classes.jar 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { Fail "d8" }

Copy-Item build\dex\classes.dex build\classes.dex -Force
Push-Location build
& "$bt\aapt.exe" add base.apk classes.dex 2>&1 | Out-Null
Pop-Location

& "$bt\zipalign.exe" -f 4 build\base.apk build\aligned.apk 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { Fail "zipalign" }

$ks = Join-Path $proj "xb.keystore"
if (-not (Test-Path $ks)) {
    & keytool -genkeypair -keystore $ks -alias xbprint -keyalg RSA -keysize 2048 -validity 10000 -storepass xbprint123 -keypass xbprint123 -dname "CN=XBPrintBridge, OU=Personal, O=Personal, L=NA, ST=NA, C=CN" 2>&1 | Out-Null
}
& "$bt\apksigner.bat" sign --ks $ks --ks-pass pass:xbprint123 --key-pass pass:xbprint123 --out build\xbprint-bridge.apk build\aligned.apk 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { Fail "sign" }

Write-Host "BUILD OK"
Get-Item build\xbprint-bridge.apk | ForEach-Object { Write-Host ("{0} KB" -f [math]::Round($_.Length/1KB,1)) }
