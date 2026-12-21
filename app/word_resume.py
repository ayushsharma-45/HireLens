"""Read visible WordprocessingML text only. Never unpack files or follow relationships."""

from io import BytesIO
import re
from xml.parsers import expat
from zipfile import ZipFile, BadZipFile
import zlib


def read_word(raw):
    try:
        return _read(raw)
    except (
        BadZipFile,
        expat.ExpatError,
        KeyError,
        RuntimeError,
        EOFError,
        zlib.error,
        LookupError,
        UnicodeError,
        OSError,
    ) as exc:
        raise ValueError(
            "Cannot read this DOCX. Save it again as an unlocked Word document."
        ) from exc


def _read(raw):
    chunks = []
    length = 0

    def append(value):
        nonlocal length
        length += len(value)
        if length > 180000:
            raise ValueError("Document exceeds 180,000 characters.")
        chunks.append(value)

    def forbidden(*args):
        raise ValueError("Unsupported XML in Word document.")

    with ZipFile(BytesIO(raw)) as archive:
        if len(archive.infolist()) > 2000 or any(
            n.lower().endswith("vbaproject.bin") for n in archive.namelist()
        ):
            raise ValueError("Choose a standard macro-free DOCX file.")
        names = ["word/document.xml"] + sorted(
            n
            for n in archive.namelist()
            if re.fullmatch(r"word/(?:header|footer)\d*\.xml", n)
        )
        if sum(archive.getinfo(n).file_size for n in names) > 12 * 1024 * 1024:
            raise ValueError("Word document is too complex. Export as PDF.")
        for name in names:
            stack = []

            def start(tag, attrs):
                local = tag.rsplit(" ", 1)[-1]
                if not stack and name == "word/document.xml" and local != "document":
                    raise ValueError("Invalid Word document.")
                if len(stack) > 128:
                    forbidden()
                stack.append(local)
                if local in ("br", "cr", "tab"):
                    append("\t" if local == "tab" else "\n")

            def end(tag):
                if stack.pop() == "p":
                    append("\n")

            def characters(value):
                if (
                    stack
                    and stack[-1] == "t"
                    and not any(k in stack for k in ("del", "moveFrom", "Fallback"))
                ):
                    append(value)

            parser = expat.ParserCreate(namespace_separator=" ")
            parser.StartDoctypeDeclHandler = forbidden
            parser.StartElementHandler = start
            parser.EndElementHandler = end
            parser.CharacterDataHandler = characters
            parser.Parse(archive.read(name), True)
    text = "".join(chunks).strip()
    if not any(c.isalpha() for c in text):
        raise ValueError("No readable text in this DOCX. Use a text-based document.")
    return [text], "Word document · Text view"
