# Burnish - CD/DVD/Blu-ray burning software
# Copyright (C) 2026 The Burnish contributors
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.

"""Disc back-end prototype: drives xorriso as a child process in dialog mode.

Usage:
    xorriso_probe.py list
    xorriso_probe.py info   <drive>
    xorriso_probe.py write  <drive> <dir> [--simulate] [--cancel-at=<percent>]
    xorriso_probe.py blank  <drive>
    xorriso_probe.py import <image file>
"""

from __future__ import annotations

import re
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field

SETUP = (
    "-pkt_output on -msg_op start_sieve - -reassure off -report_about UPDATE "
    "-abort_on NEVER -iso_rr_pattern off -disk_pattern off "
    "-pacifier interval=0.1"
)
PACKET = re.compile(r"^([RIM]):(\d+): ?(.*)$")
EVENT = re.compile(r"^(\w+) : (\w+) : (.*)$")
# xorriso 1.5.6 prints "Writing:  90112s  68.6%  fifo 100%  buf  50%", not the
# "Writing: sector X of Y" format its man page documents.
PROGRESS = re.compile(r"Writing:\s+(\d+)s\s+([\d.]+)%\s+fifo\s+(\d+)%\s+buf\s+(\d+)%")


def quote(text: str) -> str:
    """Quotes a word for xorriso's dialog parser."""
    return "'" + text.replace("'", "'\"'\"'") + "'"


@dataclass
class Reply:
    results: list[str] = field(default_factory=list)
    events: list[tuple[str, str, str]] = field(default_factory=list)  # source, severity, text
    exit_code: int | None = None

    def worst(self) -> str:
        order = ["DEBUG", "UPDATE", "NOTE", "HINT", "WARNING", "SORRY", "FAILURE", "FATAL", "ABORT"]
        levels = [order.index(s) for _, s, _ in self.events if s in order]
        return order[max(levels)] if levels else "NONE"


class Xorriso:
    """One xorriso process. Each call to run() sends commands and waits for its mark."""

    def __init__(self) -> None:
        self.proc = subprocess.Popen(
            ["xorriso", "-dialog", "on"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1,
        )
        self.mark = 0
        self.run(SETUP)

    def run(self, commands: str, on_progress=None) -> Reply:
        self.mark += 1
        assert self.proc.stdin and self.proc.stdout
        self.proc.stdin.write(f"{commands} -mark {self.mark}\n")
        self.proc.stdin.flush()

        reply = Reply()
        pending = ""
        for raw in self.proc.stdout:
            match = PACKET.match(raw.rstrip("\n"))
            if not match:
                continue  # Banner and prompt text before -pkt_output takes effect.
            channel, flags, payload = match.groups()
            if channel == "M":
                if payload.strip() == str(self.mark):
                    return reply
                continue
            # Bit 0 clear means the payload continues on the next packet.
            if not int(flags) & 1:
                pending += payload
                continue
            line, pending = pending + payload, ""
            if channel == "R":
                reply.results.append(line)
            elif event := EVENT.match(line):
                reply.events.append(event.groups())
                progress = PROGRESS.search(event.group(3))
                if progress and on_progress:
                    sector, percent, fifo, buf = progress.groups()
                    on_progress(int(sector), float(percent), int(fifo), int(buf))
        reply.exit_code = self.proc.wait()
        return reply

    def interrupt(self) -> None:
        self.proc.send_signal(signal.SIGINT)

    def close(self) -> int:
        if self.proc.poll() is None:
            self.run("-end")
        return self.proc.wait()


def print_reply(reply: Reply, results: bool = True) -> None:
    if results:
        for line in reply.results:
            print(f"  R  {line}")
    for source, severity, text in reply.events:
        if severity != "UPDATE":
            print(f"  I  [{source} {severity}] {text}")
    print(f"  worst severity: {reply.worst()}")


def cmd_list() -> int:
    x = Xorriso()
    print_reply(x.run("-devices"))
    return x.close()


def cmd_info(drive: str) -> int:
    x = Xorriso()
    print_reply(x.run(f"-outdev {quote(drive)} -toc -tell_media_space -list_profiles out"))
    # The sieve hands back fields without scraping the report text.
    for name in ("Media current:", "Media status :", "Media summary:"):
        reply = x.run(f"-msg_op read_sieve {quote(name)}")
        print(f"  sieve {name!r}: {reply.results[3:-1]}")
    return x.close()


def cmd_write(drive: str, src: str, simulate: bool, cancel_at: int) -> int:
    x = Xorriso()
    last_decile = -1
    cancelled = False

    def on_progress(sector: int, percent: float, fifo: int, buf: int) -> None:
        nonlocal last_decile, cancelled
        if int(percent) // 10 != last_decile:
            print(f"  progress: {percent:5.1f}%  sector {sector}  fifo {fifo}%  buf {buf}%")
            last_decile = int(percent) // 10
        if cancel_at >= 0 and percent >= cancel_at and not cancelled:
            print(f"  cancelling at {percent}% (SIGINT)")
            x.interrupt()
            cancelled = True

    start = time.monotonic()
    reply = x.run(
        f"-dev {quote(drive)} -joliet on -dummy {'on' if simulate else 'off'} "
        f"-map {quote(src)} / -commit",
        on_progress,
    )
    print(f"  finished in {int((time.monotonic() - start) * 1000)} ms")
    print_reply(reply, results=False)
    if reply.exit_code is not None:
        print(f"  xorriso exited with {reply.exit_code}")
        return reply.exit_code
    return x.close()


def cmd_blank(drive: str) -> int:
    x = Xorriso()
    print_reply(x.run(f"-outdev {quote(drive)} -blank as_needed"))
    return x.close()


def cmd_import(path: str) -> int:
    x = Xorriso()
    # -find reads arguments up to "--"; without it, the -mark is swallowed.
    print_reply(x.run(f"-indev {quote(path)} -find / -exec lsdl --"))
    return x.close()


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 64
    command, args = argv[1], argv[2:]
    if command == "list" and not args:
        return cmd_list()
    if command == "info" and len(args) == 1:
        return cmd_info(args[0])
    if command == "write" and len(args) >= 2:
        simulate = "--simulate" in args[2:]
        cancel_at = next((int(a.split("=", 1)[1]) for a in args[2:]
                          if a.startswith("--cancel-at=")), -1)
        return cmd_write(args[0], args[1], simulate, cancel_at)
    if command == "blank" and len(args) == 1:
        return cmd_blank(args[0])
    if command == "import" and len(args) == 1:
        return cmd_import(args[0])
    print(__doc__, file=sys.stderr)
    return 64


if __name__ == "__main__":
    sys.exit(main(sys.argv))
