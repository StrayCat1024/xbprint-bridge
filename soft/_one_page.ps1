
$P = "G6EYL7NRMJCYNN55"
adb -s $P push "C:\Users\38110\Documents\deepseek_harness\xb\soft\out\one.prn" /data/local/tmp/one.prn | Out-Null
Write-Host "pushed"
for ($i = 0; $i -lt 300; $i++) {
  $t = adb -s $P shell "printf 'GET / HTTP/1.0\r\n\r\n' | nc -w 4 192.168.4.1 80" 2>$null
  $line = ($t | Select-String -Pattern 'USB port status') -join ' '
  if ($line -match '0x([0-9a-fA-F]{1,2})') {
    $v = [Convert]::ToInt32($matches[1], 16)
    $paper = (($v -band 0x20) -ne 0)
    $err = (($v -band 0x08) -eq 0)
    Write-Host ("t={0} port=0x{1:x2} paperEmpty={2} err={3}" -f $i, $v, $paper, $err)
    if (-not $paper -and -not $err) {
      Write-Host "PAPER OK -> sending one page"
      $sw = [Diagnostics.Stopwatch]::StartNew()
      adb -s $P shell "cat /data/local/tmp/one.prn | nc -w 180 192.168.4.1 9100"
      $sw.Stop()
      Write-Host ("SENT in {0:N1} s" -f $sw.Elapsed.TotalSeconds)
      Start-Sleep -Seconds 8
      $t2 = adb -s $P shell "printf 'GET / HTTP/1.0\r\n\r\n' | nc -w 6 192.168.4.1 80" 2>$null
      ($t2 | Select-String -Pattern 'net:|printer:') | Select-Object -Last 6 | ForEach-Object { Write-Host $_ }
      break
    }
  } else {
    Write-Host ("t={0} no status line" -f $i)
  }
  Start-Sleep -Seconds 3
}