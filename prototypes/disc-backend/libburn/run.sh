#!/bin/sh
# Runs every prototype step against libburn stdio: pseudo-drives.
set -u
work=/tmp/probe
rm -rf "$work" && mkdir -p "$work/src/Mixed Case Folder/deeper" "$work/out"
printf 'hello\n' > "$work/src/Mixed Case Folder/deeper/A file with a long name that ISO9660 level 1 would truncate.txt"
printf '#!/bin/sh\necho hi\n' > "$work/src/script.sh" && chmod 755 "$work/src/script.sh"
printf 'unicode\n' > "$work/src/Ünïcödé — names.txt"
ln -s "script.sh" "$work/src/link-to-script"
head -c 64M /dev/urandom > "$work/src/random.bin"

step() { printf '\n== %s\n$ %s\n' "$1" "$2"; sh -c "$2"; printf '(exit %s)\n' "$?"; }

dpkg-query -W -f='${Package} ${Version}\n' libburn4t64 libisofs6t64 libisoburn1t64 xorriso 2>/dev/null \
    || dpkg-query -W -f='${Package} ${Version}\n' 'libburn*' 'libisofs*' 'libisoburn*' xorriso
step "List drives (none in a container)" "burn_probe list"
step "Media info for a new stdio: target" "burn_probe info stdio:$work/out/disc.iso"
step "Simulated write" "burn_probe write stdio:$work/out/sim.iso $work/src --simulate; ls -l $work/out"
step "Write an ISO built on the fly" "burn_probe write stdio:$work/out/disc.iso $work/src"
step "Media info after writing" "burn_probe info stdio:$work/out/disc.iso"
step "Read the tree back (multisession import path)" "burn_probe import $work/out/disc.iso"
step "Write with libisofs profile 1 (keeps file modes)" "burn_probe write stdio:$work/out/backup.iso $work/src --profile=1 >/dev/null && burn_probe import $work/out/backup.iso | grep -E 'script|Rock'"
step "Check the image with xorriso" "xorriso -indev $work/out/disc.iso -pvd_info -find / -exec lsdl 2>&1 | tail -n 25"
step "Cancel a write at 30%" "burn_probe write stdio:$work/out/cancel.iso $work/src --cancel-at=30; ls -l $work/out/cancel.iso"
step "Drive is usable after cancel" "burn_probe write stdio:$work/out/cancel.iso $work/src && burn_probe info stdio:$work/out/cancel.iso"
step "Blank a stdio: target" "burn_probe blank stdio:$work/out/disc.iso; ls -l $work/out/disc.iso"
step "Write to a sequential stdio: target (a pipe)" "burn_probe write stdio:/dev/null $work/src"
step "Real device path that doesn't exist" "burn_probe info /dev/sr0"
