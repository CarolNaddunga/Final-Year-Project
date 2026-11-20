"""Retrieve bounded prefixes of selected LO2v2 logs, never whole archives.
Run from project root. Sampling is deterministic convenience sampling, not random sampling.
"""

import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import zlib

ROOT = Path("data/raw/lo2pilot")
URL = "https://zenodo.org/records/18937117/files/"


def fetch(archive, start, stop):
    import tempfile

    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "part"
        headers = Path(temp) / "headers"
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "1",
                "--max-time",
                "45",
                "--max-filesize",
                str(stop - start + 1),
                "-D",
                str(headers),
                "--range",
                f"{start}-{stop}",
                URL + archive + f"?pilotbytes={start}-{stop}",
                "-o",
                str(path),
            ],
            check=True,
        )
        if f"bytes {start}-{stop}/" not in headers.read_text().lower():
            raise ValueError("Server did not return the requested byte range")
        return path.read_bytes()


def directory(data):
    pos = data.find(b"PK\x01\x02")
    while pos >= 0 and pos + 46 < len(data) and data[pos : pos + 4] == b"PK\x01\x02":
        a = struct.unpack_from("<4s6H3I5H2I", data, pos)
        n, e, c = a[10:13]
        end = pos + 46 + n + e + c
        if end > len(data):
            break
        name = data[pos + 46 : pos + 46 + n].decode()
        extra = data[pos + 46 + n : pos + 46 + n + e]
        off = a[16]
        if off == 0xFFFFFFFF:
            k = 0
            while k + 4 <= len(extra):
                tag, length = struct.unpack_from("<HH", extra, k)
                if tag == 1:
                    displacement = 8 * ((a[9] == 0xFFFFFFFF) + (a[8] == 0xFFFFFFFF))
                    off = struct.unpack_from("<Q", extra, k + 4 + displacement)[0]
                    break
                k += 4 + length
        yield name, off, a[8], a[4]
        pos = end


def read_member(archive, entry, limit):
    name, off, size, method = entry
    prefix = fetch(archive, off, off + 29)
    a = struct.unpack("<4s5H3I2H", prefix)
    if a[0] != b"PK\x03\x04" or method != 8:
        raise ValueError(name)
    start = off + 30 + a[-2] + a[-1]
    compressed = fetch(archive, start, start + min(size, limit) - 1)
    raw = zlib.decompressobj(-15).decompress(compressed)
    return raw if size <= limit else raw.rsplit(b"\n", 1)[0] + b"\n"


def archived_task_sources():
    # Central-directory offset and size from the end-of-central-directory record
    # in the pinned Zenodo release. Re-reading the tail avoids guessing ZIP offsets.
    url = URL + "light-oauth2.zip?pilotpart=directory"
    tail = subprocess.check_output(
        [
            "curl",
            "-fsSL",
            "--max-time",
            "30",
            "--max-filesize",
            "65536",
            "--range",
            "-65536",
            url,
        ]
    )
    marker = tail.rfind(b"PK\x05\x06")
    if marker < 0:
        raise ValueError("Missing ZIP directory")
    size, start = struct.unpack_from("<4s4H2IH", tail, marker)[5:7]
    for entry in directory(fetch("light-oauth2.zip", start, start + size - 1)):
        if entry[0].endswith(("/locust_client.py", "/locust_user.py")):
            (ROOT / Path(entry[0]).name).write_bytes(
                read_member("light-oauth2.zip", entry, 200000)
            )


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    archived_task_sources()
    manifest = []
    for i in [0, 8, 24, 42, 60, 77, 91]:
        start = 65179575552 + i * 434088396 // 100
        entries = directory(fetch("LO2v2.zip", start, start + 450000 - 1))
        valid = [
            r
            for r in entries
            if re.search(r"/LO2_run_\d+/[^/]+/locust.log$", r[0]) and r[2] > 50000
        ]
        if not valid:
            continue
        name, off, size, method = valid[0]
        run, test = name.split("/")[-3:-1]
        dest = ROOT / f"{run}--{test}.log"
        if not dest.exists():
            dest.write_bytes(read_member("LO2v2.zip", valid[0], 160000))
        manifest.append(
            dict(
                source=name,
                file=dest.name,
                compressed_prefix_bound=160000,
                offset=off,
                sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
            )
        )
        (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2))
        print(run, test, flush=True)


if __name__ == "__main__":
    main()
