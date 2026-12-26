#!/data/data/com.termux/files/usr/bin/bash
# Pasang atau update WarungBot. Setelan pribadi di ~/.warungbot tidak disentuh.
set -e
CABANG="${WARUNGBOT_CABANG:-claude/eloquent-ptolemy-1qi6on}"
ASAL="https://raw.githubusercontent.com/dias11311-prog/uangku/$CABANG/warungbot"
TUJUAN="$HOME/warungbot"

command -v python >/dev/null && python -c "import numpy" 2>/dev/null || pkg install -y python python-numpy
command -v curl >/dev/null || pkg install -y curl

SEMENTARA="$(mktemp -d)"
trap 'rm -rf "$SEMENTARA"' EXIT
for f in warungbot.py mesin.py baca.py hp.py layar.py minigame.py mancing.py iklan.py belanja.py sampingan.py angkut.py tampilan.py harian.py noda.py lawan.py laundry.py padi.py saklar.py config.json template.npz bawaan.npz panel.html panel.webmanifest panel-sw.js ikon.png pasang.sh; do
  curl -fsSL "$ASAL/$f" -o "$SEMENTARA/$f"
done
mkdir -p "$TUJUAN"
mv -f "$SEMENTARA"/* "$TUJUAN/"

cat > "$PREFIX/bin/warungbot" <<'X'
#!/data/data/com.termux/files/usr/bin/bash
if [ "$1" = update ]; then
  # Pemasang terbaru dulu, supaya file baru ikut terunduh.
  p="$(curl -fsSL https://raw.githubusercontent.com/dias11311-prog/uangku/claude/eloquent-ptolemy-1qi6on/warungbot/pasang.sh)" || { echo "GAGAL: cek internet"; exit 1; }
  exec bash -c "$p"
fi
termux-wake-lock 2>/dev/null || true
trap 'termux-wake-unlock 2>/dev/null || true' EXIT
python "$HOME/warungbot/warungbot.py" "$@"
X
chmod +x "$PREFIX/bin/warungbot"
echo "Selesai. Tes dulu: warungbot cek    Jalankan: warungbot"
