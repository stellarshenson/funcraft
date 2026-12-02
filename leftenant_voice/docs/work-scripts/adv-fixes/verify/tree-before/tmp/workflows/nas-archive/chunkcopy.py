"""Copy one file to the flaky NFS share in verified chunks.

usage: chunkcopy.py SRC DST
Each chunk is written, fsynced, read back and compared; a failed chunk is retried up to 5 times.
Chunks that already match are skipped, so a rerun resumes.
"""
import os
import sys
import time

CHUNK = 256 * 1024 * 1024
TRIES = 5


def matches(fd: int, offset: int, data: bytes) -> bool:
    """Return True when the destination holds `data` at `offset`."""
    try:
        return os.pread(fd, len(data), offset) == data
    except OSError:
        return False


def write_chunk(fd: int, offset: int, data: bytes) -> None:
    """Write, fsync and verify one chunk; raise OSError after TRIES failures."""
    last: Exception | None = None
    for attempt in range(TRIES):
        try:
            os.pwrite(fd, data, offset)
            os.fsync(fd)
            if matches(fd, offset, data):
                return
            last = OSError("read-back mismatch")
        except OSError as err:
            last = err
        print(f"retry {attempt + 1} at {offset}: {last}", flush=True)
        time.sleep(5)
    raise OSError(f"chunk at {offset} failed {TRIES} times: {last}")


def main(src: str, dst: str) -> None:
    """Copy src to dst chunk by chunk."""
    size = os.path.getsize(src)
    fd = os.open(dst, os.O_RDWR | os.O_CREAT)
    with open(src, "rb") as f:
        for offset in range(0, size, CHUNK):
            data = f.read(CHUNK)
            if not matches(fd, offset, data):
                write_chunk(fd, offset, data)
            if offset // CHUNK % 20 == 0:
                print(f"{offset / size:.0%}", flush=True)
    if os.fstat(fd).st_size != size:
        os.ftruncate(fd, size)
    os.close(fd)
    print("DONE", dst, flush=True)


main(sys.argv[1], sys.argv[2])
