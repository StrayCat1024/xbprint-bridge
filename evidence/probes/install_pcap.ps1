$adb = "C:\Users\38110\Desktop\big\platform-tools\adb.exe"
$apk = "C:\Users\38110\Documents\deepseek_harness\xb\tools\pcapdroid.apk"
$found = $false
for ($i = 0; $i -lt 120; $i++) {
  $lines = @(& $adb devices 2>&1)
  if ($lines -match "device$") { $found = $true; break }
  Start-Sleep -Seconds 5
}
if (-not $found) { Write-Output "TIMEOUT"; exit 0 }
Write-Output "DEVICE OK"
& $adb shell getprop ro.product.model 2>&1
& $adb install -r $apk 2>&1 | Select-Object -Last 3
& $adb shell monkey -p com.emanuelef.remote_capture -c android.intent.category.LAUNCHER 1 2>&1 | Select-Object -Last 2