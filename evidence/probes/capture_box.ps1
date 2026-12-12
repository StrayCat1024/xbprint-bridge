
# 需要管理员权限
$ErrorActionPreference = 'Stop'
$id = [Security.Principal.WindowsIdentity]::GetCurrent()
$p = New-Object Security.Principal.WindowsPrincipal($id)
if (-not $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  Write-Host "需要以管理员身份运行此脚本"
  exit 1
}
$iface = "以太网"
$boxIp = "192.168.1.112"
$outDir = "C:\Users\38110\Documents\deepseek_harness\xb\out"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$dump = Join-Path $outDir "box_capture.bin"
$meta = Join-Path $outDir "box_capture.log"
"" | Set-Content $meta

Write-Host "== 添加别名 $boxIp =="
netsh interface ipv4 add address "$iface" $boxIp 255.255.255.0 2>&1 | Out-Null

$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Any, 9100)
$listener.Start()
Write-Host "== 监听 9100，等待 300 秒 =="
"listening $(Get-Date -Format o)" | Add-Content $meta
$deadline = (Get-Date).AddSeconds(300)
$fs = [System.IO.File]::Create($dump)
try {
  while ((Get-Date) -lt $deadline) {
    if (-not $listener.Pending()) { Start-Sleep -Milliseconds 100; continue }
    $client = $listener.AcceptTcpClient()
    $ep = $client.Client.RemoteEndPoint.ToString()
    "$(Get-Date -Format HH:mm:ss.fff) CONNECT from $ep" | Add-Content $meta
    $stream = $client.GetStream()
    $buf = New-Object byte[] 65536
    $total = 0
    $client.ReceiveTimeout = 20000
    try {
      while ($true) {
        $n = $stream.Read($buf, 0, $buf.Length)
        if ($n -le 0) { break }
        $fs.Write($buf, 0, $n)
        $total += $n
      }
    } catch {}
    "$(Get-Date -Format HH:mm:ss.fff) CLOSED bytes=$total" | Add-Content $meta
    $client.Close()
    $fs.Flush()
  }
} finally {
  $fs.Close()
  $listener.Stop()
  Write-Host "== 移除别名 =="
  netsh interface ipv4 delete address "$iface" $boxIp 2>&1 | Out-Null
}
"done $(Get-Date -Format o)" | Add-Content $meta
Get-Content $meta
