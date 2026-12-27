"""Saves proof photos in backend/uploads, which git ignores."""
import os
import re
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile

FOLDER = Path(os.environ.get("UPLOAD_DIR", Path(__file__).resolve().parent.parent / "uploads"))
MAX_BYTES = 4 * 1024 * 1024
NAME = re.compile(r"[0-9a-f]{32}\.jpg")

# Parts of a JPEG that can hold where and when it was taken: EXIF and XMP (E1),
# Photoshop data (ED) and comments (FE).
PRIVATE_PARTS = {0xE1, 0xED, 0xFE}


def strip_private_parts(data: bytes) -> bytes:
    """The page already removes these. This makes sure, whatever sent the photo."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG")
    out, i = bytearray(data[:2]), 2
    while True:
        if i + 4 > len(data) or data[i] != 0xFF:
            raise ValueError("broken JPEG")
        kind = data[i + 1]
        end = i + 2 + int.from_bytes(data[i + 2 : i + 4], "big")
        if kind == 0xDA:  # the picture itself starts here
            return bytes(out) + data[i:]
        if kind not in PRIVATE_PARTS:
            out += data[i:end]
        i = end


def save(upload: UploadFile) -> str:
    data = upload.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "That photo is too big. Try another one.")
    try:
        data = strip_private_parts(data)
    except ValueError:
        raise HTTPException(415, "That file isn't a photo we can read. Try another one.")
    FOLDER.mkdir(parents=True, exist_ok=True)
    name = f"{uuid4().hex}.jpg"
    (FOLDER / name).write_bytes(data)
    return name


def path_of(name: str) -> Path:
    if not NAME.fullmatch(name) or not (FOLDER / name).is_file():
        raise HTTPException(404, "That photo no longer exists.")
    return FOLDER / name


def remove(name: str | None):
    if name:
        (FOLDER / name).unlink(missing_ok=True)
