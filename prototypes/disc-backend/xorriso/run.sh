#!/bin/sh
# Runs the same steps as the libburn prototype, through xorriso's dialog mode.
set -u
work=/tmp/probe
probe="python3 /src/xorriso_probe.py"
rm -rf "$work" && mkdir -p "$work/src/Mixed Case Folder/deeper" "$work/out"
printf 'hello\n' > "$work/src/Mixed Case Folder/deeper/A file with a long name that ISO9660 level 1 would truncate.txt"
printf '#!/bin/sh\necho hi\n' > "$work/src/script.sh" && chmod 755 "$work/src/script.sh"
printf 'unicode\n' > "$work/src/Ünïcödé — names.txt"
ln -s "script.sh" "$work/src/link-to-script"
head -c 512M /dev/urandom > "$work/src/random.bin"

step() { printf '\n== %s\n$ %s\n' "$1" "$2"; sh -c "$2"; printf '(exit %s)\n' "$?"; }

dpkg-query -W -f='${Package} ${Version}\n' xorriso python3
step "List drives (none in a container)" "$probe list"
step "Media info for a new stdio: target" "$probe info stdio:$work/out/disc.iso"
step "Simulated write" "$probe write stdio:$work/out/sim.iso $work/src --simulate; ls -l $work/out"
step "Write an ISO built on the fly" "$probe write stdio:$work/out/disc.iso $work/src"
step "Media info after writing" "$probe info stdio:$work/out/disc.iso"
step "Read the tree back" "$probe import $work/out/disc.iso"
step "Append a second session" "mkdir -p $work/more && echo second > $work/more/second.txt && $probe write stdio:$work/out/disc.iso $work/more && $probe info stdio:$work/out/disc.iso"
step "Cancel a write at 30%" "$probe write stdio:$work/out/cancel.iso $work/src --cancel-at=30; ls -l $work/out/cancel.iso"
step "Drive is usable after cancel" "$probe write stdio:$work/out/cancel.iso $work/src && $probe info stdio:$work/out/cancel.iso"
step "Blank a stdio: target" "$probe blank stdio:$work/out/disc.iso; ls -l $work/out/disc.iso; $probe info stdio:$work/out/disc.iso | grep -E 'status|summary'"
step "Real device path that doesn't exist" "$probe info /dev/sr0"
