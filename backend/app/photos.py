"""Checks proof photos and keeps them in the database."""
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from sqlalchemy import delete
from sqlalchemy.orm import Session

from .models import Photo

MAX_BYTES = 4 * 1024 * 1024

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


def save(db: Session, upload: UploadFile) -> str:
    data = upload.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "That photo is too big. Try another one.")
    try:
        data = strip_private_parts(data)
    except ValueError:
        raise HTTPException(415, "That file isn't a photo we can read. Try another one.")
    name = f"{uuid4().hex}.jpg"
    db.add(Photo(name=name, data=data))
    return name


def load(db: Session, name: str) -> bytes:
    photo = db.get(Photo, name)
    if photo is None:
        raise HTTPException(404, "That photo no longer exists.")
    return photo.data


def remove(db: Session, name: str | None):
    db.execute(delete(Photo).where(Photo.name == name))
