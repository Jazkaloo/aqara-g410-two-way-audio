#!/usr/bin/env python3
"""Talk through the Aqara G410 doorbell: go2rtc -> this script -> doorbell speaker.

go2rtc starts this script when someone taps the talk button and delivers the microphone on
stdin as G.711 A-law, 8 kHz, mono. ffmpeg turns that into AAC-LC (ADTS, 16 kHz), which goes
to the local voice channel of the doorbell:
  control  TCP 54324: FE EF | type (1) | length (2) | payload | CRC-16 (2)
                      type 0 = start, 1 = stop, 2 = ack, 3 = heartbeat
  audio    UDP 54323: RTP, payload type 97, one ADTS frame per packet

Usage: talk.py <private IPv4 address of the doorbell> [gain, default 4.0] [announce]
       announce: used for spoken sentences. A call always goes first: an announcement does
       not start during a call (status 3) and is stopped when a call starts (status 4).
Log:   porchcall.log next to this script (times and levels only, never audio)

MIT License, see LICENSE. Based on klingel_sprechen.py, Copyright (c) 2026 Manama2011
(github.com/Manama2011/aqara-g400-g410-gegensprechen), and the protocol research of absent42
(github.com/absent42/aqara-doorbell), Copyright (c) 2025-2026 Dan Gibson.
Developed by Jazkaloo and Claude (Anthropic).
"""
import fcntl
import ipaddress
import os
import random
import select
import signal
import socket
import struct
import subprocess
import sys
import threading
import time

CONTROL_PORT, AUDIO_PORT = 54324, 54323
START, STOP, ACK, HEARTBEAT = 0, 1, 2, 3
SILENCE_S = 10     # close the voice session after this long without audio
MAX_S = 180        # safety stop
RETRY_S = 1.0      # pause between connection attempts
BEHIND_S = 0.20    # further behind than this: catch up by dropping old audio
CAUGHT_UP_S = 0.04
PAUSE_S = 0.30     # silence after which a pause in the speech has begun
TRIM_S = 0.50      # at most this much of every pause is left out, see Pacer
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "porchcall.log")


def log(text):
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 200_000:
            os.replace(LOG, LOG + ".1")
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} [{os.getpid()}] {text}\n")
    except OSError:
        pass


def crc16(data):
    c = 0xFFFF
    for b in data:
        c ^= b
        for _ in range(8):
            c = (c >> 1) ^ 0x8408 if c & 1 else c >> 1
    return (~c) & 0xFFFF


def packet(kind, value):
    body = struct.pack(">BHQ", kind, 8, value)
    return b"\xFE\xEF" + body + struct.pack(">H", crc16(body))


def alaw_level(a):
    a ^= 0x55
    t, seg = (a & 0x0F) << 4, (a & 0x70) >> 4
    return t + 8 if seg == 0 else (t + 0x108) << (seg - 1)


LEVEL = [alaw_level(i) for i in range(256)]


class Session:
    """One voice session: TCP for control and heartbeats, UDP for audio."""

    def __init__(self, ip):
        self.ip = ip
        self.id = int(time.time() * 1000)
        self.ssrc = random.randint(1, 0x7FFFFFFF)
        self.seq = 0
        self.dead = False
        self.lock = threading.Lock()
        self.done = threading.Event()
        self.udp = None
        self.refused = 0
        self.heartbeats = 0
        self.tcp = socket.create_connection((ip, CONTROL_PORT), timeout=2)
        try:
            self.tcp.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self._request(START)
            self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.udp.connect((ip, AUDIO_PORT))   # connected, so that a refusal is reported
        except OSError:
            self.tcp.close()
            raise
        threading.Thread(target=self._heartbeats, daemon=True).start()

    def _read(self, n):
        data = b""
        while len(data) < n:
            part = self.tcp.recv(n - len(data))
            if not part:
                raise OSError("doorbell closed the connection")
            data += part
        return data

    def _request(self, kind):
        """Send a packet and wait for the ack, even if it arrives in pieces."""
        with self.lock:
            self.tcp.sendall(packet(kind, self.id))
            for _ in range(5):
                header = self._read(5)
                if header[:2] != b"\xFE\xEF":
                    raise OSError("unexpected reply from the doorbell")
                length = struct.unpack(">H", header[3:5])[0]
                if length > 1024:
                    raise OSError("unexpected reply from the doorbell")
                payload = self._read(length + 2)
                if header[2] == ACK:
                    if length < 1 or payload[0] != 0:
                        raise OSError("doorbell refuses the voice session (maybe someone else is talking)")
                    return
            raise OSError("no ack from the doorbell")

    def _heartbeats(self):
        errors = 0
        while not self.done.wait(5):
            try:
                self._request(HEARTBEAT)
                self.heartbeats += 1
                errors = 0
            except TimeoutError:
                errors += 1
            except OSError:
                errors = 3
            if errors >= 3:
                self.dead = True
                return

    def send(self, frame):
        header = struct.pack(">BBHII", 0x80, 97, self.seq & 0xFFFF, (self.seq * 1024) & 0xFFFFFFFF, self.ssrc)
        self.seq += 1
        try:
            self.udp.send(header + frame)
        except OSError:
            self.refused += 1

    def close(self):
        self.done.set()
        try:
            if self.lock.acquire(timeout=1):
                try:
                    self.tcp.sendall(packet(STOP, self.id))
                finally:
                    self.lock.release()
        except OSError:
            pass
        for s in (self.tcp, self.udp):
            if s:
                s.close()


class Pacer:
    """Decide which audio to leave out, so that delay does not stay for the rest of the call.

    The doorbell plays everything back to back. Delay from a network hiccup, or from the doorbell itself
    while its speaker starts, would therefore never go away. Three ways to catch up:
    - far behind: leave out audio, also speech, until it is on time again
    - a little behind: leave out silence, also the short one between words
    - on time, as far as we know: leave out part of each pause, because the delay of the doorbell itself
      cannot be seen from here
    """

    def __init__(self, trim):
        self.trim = trim   # may silence be left out?
        self.floor, self.quiet_s, self.trimmed_s = 60.0, 0.0, 0.0
        self.dropped_s = self.pauses_s = 0.0
        self.restart()

    def restart(self):
        self.clock, self.catching_up = 0.0, False   # clock: when the doorbell has played everything

    def keep(self, levels, now):
        length = len(levels) / 8000.0
        self.clock = max(self.clock, now)
        behind = self.clock - now
        self.catching_up = behind > (CAUGHT_UP_S if self.catching_up else BEHIND_S)
        if self.catching_up:
            self.dropped_s += length
            return False
        if self.trim and self._silence_to_spare(max(levels), length, behind):
            self.pauses_s += length
            return False
        self.clock += length
        return True

    def _silence_to_spare(self, peak, length, behind):
        self.floor = min(peak, self.floor * 1.005 + 0.1)   # background noise: quickly down, slowly up
        if peak > min(max(100.0, self.floor * 1.8), 400.0):
            self.quiet_s = self.trimmed_s = 0.0
            return False
        self.quiet_s += length
        if behind > CAUGHT_UP_S:
            return self.quiet_s > 0.06
        if self.quiet_s <= PAUSE_S or self.trimmed_s >= TRIM_S:
            return False
        self.trimmed_s += length
        return True


class Finished(Exception):
    pass


def stop_announcement(lock):
    """A call starts: stop the announcement that holds the lock, and wait for the doorbell."""
    told, until = False, time.monotonic() + 1.5
    while time.monotonic() < until:
        if not told:
            try:
                lock.seek(0)
                os.kill(int(lock.read()), signal.SIGTERM)
                told = True
                log("announcement stopped, a call starts")
            except (OSError, ValueError):
                pass   # it has only just started, try again
        try:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            return
        except OSError:
            time.sleep(0.02)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    try:
        ip = ipaddress.IPv4Address(sys.argv[1])
        gain = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0
    except ValueError as err:
        sys.exit(f"Invalid argument: {err}")
    if not ip.is_private or not 0.1 <= gain <= 10:
        sys.exit("Give a private IPv4 address and a gain between 0.1 and 10")
    ip = str(ip)
    announce = len(sys.argv) > 3 and sys.argv[3] == "announce"
    lock = None   # keeps the file open, and with that the lock, until this script ends
    try:
        lock = open(os.path.join(os.path.dirname(LOG), f"talk-{ip}.lock"), "a+")
        fcntl.flock(lock, (fcntl.LOCK_EX if announce else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        if announce:
            lock.truncate(0)
            lock.write(str(os.getpid()))
            lock.flush()
    except OSError:
        if announce and lock:
            log("announcement skipped, someone is talking")
            sys.exit(3)
        if lock:
            stop_announcement(lock)

    def stop(*_):
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        raise Finished("stopped by a call" if announce else "stopped by go2rtc")

    signal.signal(signal.SIGTERM, stop)

    # The limiter prevents clipping: the audio is amplified a lot first.
    ff = subprocess.Popen(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-fflags", "nobuffer", "-flags", "low_delay",
         "-probesize", "32", "-analyzeduration", "0", "-f", "alaw", "-ar", "8000", "-ac", "1", "-i", "pipe:0",
         "-af", f"highpass=f=120,volume={gain:.2f},alimiter=limit=0.7:level=disabled",
         "-c:a", "aac", "-profile:a", "aac_low", "-b:a", "32k", "-ar", "16000", "-ac", "1",
         "-flush_packets", "1", "-f", "adts", "pipe:1"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0,
        start_new_session=True)  # so the stop signal of go2rtc only reaches this script
    st = {"session": None, "frames": 0, "bytes": 0, "peak": 0, "sum": 0, "refused": 0, "heartbeats": 0}
    warm = threading.Event()

    def forward():
        buf = bytearray()
        while True:
            chunk = ff.stdout.read(4096)
            if not chunk:
                return
            warm.set()
            buf += chunk
            while len(buf) >= 7:
                n = ((buf[3] & 0x03) << 11) | (buf[4] << 3) | (buf[5] >> 5)
                if buf[0] != 0xFF or (buf[1] & 0xF0) != 0xF0 or n < 7:
                    del buf[0]
                    continue
                if len(buf) < n:
                    break
                session = st["session"]
                if session and not session.dead:
                    session.send(bytes(buf[:n]))
                    st["frames"] += 1
                del buf[:n]

    reader = threading.Thread(target=forward, daemon=True)
    reader.start()
    started, next_try, reason = time.monotonic(), 0.0, "microphone off"
    interrupted = False
    pacer = Pacer(trim=not announce)

    def close_session():
        session, st["session"] = st["session"], None
        if session:
            session.close()
            st["refused"] += session.refused
            st["heartbeats"] += session.heartbeats

    try:
        # warm up ffmpeg with silence, otherwise its start-up time stays as delay for the whole call
        ff.stdin.write(b"\xD5" * 2400)
        warm.wait(2)
        while True:
            if time.monotonic() - started > MAX_S:
                raise Finished("maximum duration reached")
            if not select.select([0], [], [], SILENCE_S)[0]:
                close_session()
                continue
            data = os.read(0, 320)
            if not data:
                break
            if st["session"] and st["session"].dead:
                log("connection to the doorbell lost, reconnecting")
                close_session()
            if st["session"] is None:
                if time.monotonic() < next_try:
                    continue
                try:
                    st["session"] = Session(ip)
                    log("voice session open")
                    # audio that arrived while opening is already too old
                    while data and select.select([0], [], [], 0)[0]:
                        data = os.read(0, 4096)
                        pacer.dropped_s += len(data) / 8000.0
                    pacer.restart()
                    continue
                except OSError as err:
                    next_try = time.monotonic() + RETRY_S
                    log(f"no voice session: {err}")
                    continue
            levels = [LEVEL[b] for b in data]
            if not pacer.keep(levels, time.monotonic()):
                continue
            st["bytes"] += len(data)
            st["peak"] = max(st["peak"], max(levels))
            st["sum"] += sum(levels)
            ff.stdin.write(data)
    except Finished as e:
        reason = str(e)
        interrupted = announce
    except OSError as e:
        reason = f"error: {e}"
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        if interrupted:
            close_session()   # silent right away
            ff.kill()
        else:
            try:
                ff.stdin.close()   # still send the last words
                ff.wait(timeout=1)
            except (OSError, subprocess.TimeoutExpired):
                ff.kill()
            reader.join(timeout=1)
            time.sleep(0.2)
            close_session()
        log(f"done ({reason}): {st['bytes'] / 8000:.1f} s audio, {pacer.dropped_s:.1f} s dropped to catch up, "
            f"{pacer.pauses_s:.1f} s of pauses left out, {st['frames']} frames, peak {st['peak'] * 100 // 32256} %, "
            f"mean {st['sum'] * 100 / max(st['bytes'], 1) / 32256:.1f} %, {st['refused']} refused, "
            f"{st['heartbeats']} heartbeats answered")
    if interrupted:
        sys.exit(4)
    if announce and not st["frames"]:
        sys.exit(3)


if __name__ == "__main__":
    main()
