
set -e
export DEBIAN_FRONTEND=noninteractive
cd /root/hplip
./configure --disable-option-checking --disable-network-build --disable-scan-build \
  --disable-fax-build --disable-gui-build --disable-dbus-build --disable-qt4 --disable-qt5 \
  2>&1 | tail -15
echo "== make hpcups =="
make -C prnt/hpcups -j4 2>&1 | tail -30
ls -l prnt/hpcups/hpcups 2>/dev/null || echo "NO BINARY"
