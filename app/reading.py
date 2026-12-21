"""Offline vocabulary normalization, PDF diagnostics and bounded local OCR."""

import os
import re
import subprocess
import time
from collections import defaultdict

import pymupdf

# A small, auditable dictionary. Always keep the original page for the reviewer.
ALIASES = {
    "About us": "कंपनी के बारे में|हमारे बारे में|sobre nosotros|acerca de nosotros|à propos de nous",
    "Benefits": "सुविधाएँ|beneficios|avantages",
    "Required skills": "आवश्यक कौशल|ज़रूरी कौशल|कौशल|habilidades requeridas|habilidades|compétences requises|compétences",
    "Requirements": "आवश्यकताएँ|योग्यता|requisitos|exigences",
    "Responsibilities": "जिम्मेदारियाँ|responsabilidades|responsabilités",
    "Preferred skills": "वांछनीय कौशल|habilidades deseables|compétences souhaitées",
    "Machine learning": "मशीन लर्निंग|मशीन अधिगम|aprendizaje automático|apprentissage automatique",
    "Deep learning": "डीप लर्निंग|aprendizaje profundo|apprentissage profond",
    "Python": "पायथन|पाइथन|पाइथॉन",
    "SQL": "एसक्यूएल|एस क्यू एल",
    "Java": "जावा",
    "Docker": "डॉकर",
    "Git": "गिट",
    "Artificial intelligence": "कृत्रिम बुद्धिमत्ता|inteligencia artificial|intelligence artificielle",
    "Data analysis": "डेटा विश्लेषण|análisis de datos|analyse de données",
    "Communication": "संचार कौशल|comunicación|communication orale",
    "Fluent English": "धाराप्रवाह अंग्रेजी|अंग्रेजी में धाराप्रवाह|inglés fluido|inglés avanzado|anglais courant",
    "No experience with": "कोई अनुभव नहीं है|sin experiencia en|sans expérience en",
    "Developed": "विकसित किया|desarrollé|desarrollado|développé|développée",
    "Built": "बनाया|बनाई|बनाए|construí|creé|construit|créé",
    "Used": "इस्तेमाल किया|उपयोग किया|utilicé|utilisé",
    "Trained": "प्रशिक्षित किया|entrené|entraîné",
    "Deployed": "तैनात किया|desplegué|déployé",
    "using": "का उपयोग करके|की मदद से|usando|utilizando|en utilisant|avec",
}
WORDS = {s.casefold(): k for k, v in ALIASES.items() for s in v.split("|")}
TERMS = re.compile(
    r"(?<!\w)(?:"
    + "|".join(map(re.escape, sorted(WORDS, key=len, reverse=True)))
    + r")(?!\w)",
    re.I,
)


def normalize(text):
    if "अनुभव" in text:
        text = re.sub(
            r"([^\n,.।;]{1,80}?)\s+(?:में|का)\s+(?:कोई )?अनुभव नहीं(?: है)?",
            r"No experience with \1",
            text,
        )
    return TERMS.sub(lambda m: WORDS.get(m[0].casefold(), m[0]), text)


def layout(page, flags):
    """A hidden OCR layer or a reversed heading can be perfectly legitimate."""
    counts = defaultdict(int)
    for span in page.get_texttrace():
        if span.get("type") == 3 or span.get("opacity", 1) < 0.05:
            label = "Invisible text layer"
        elif span.get("size", 10) < 2.5:
            label = "Very small text"
        elif span.get("color") and min(span["color"]) >= 0.97:
            label = "Near-white text"
        else:
            continue
        counts[label] += len(span.get("chars", ()))
    for label, n in counts.items():
        if n >= 8:
            flags.append(
                f"{label} on page {page.number + 1} ({n} characters). Check the original layout or OCR layer."
            )


def read_pages(doc, flags=None):
    deadline = time.monotonic() + 45
    pages = []
    recognized = []
    for page in doc:
        text = page.get_text("text", sort=True).replace("\x00", "").strip()
        if flags is not None:
            try:
                layout(page, flags)
            except (RuntimeError, ValueError, TypeError):
                flags.append(f"Layout unavailable on page {page.number + 1}.")
        if (
            sum(c.isalpha() for c in text) < 8
            and page.get_images()
            and os.getenv("HIRELENS_OCR", "1") != "0"
            and time.monotonic() < deadline
        ):
            try:
                scale = min(2.6, 2800 / max(1, page.rect.width, page.rect.height))
                pix = page.get_pixmap(
                    dpi=None, matrix=pymupdf.Matrix(scale, scale), alpha=False
                )
                result = subprocess.run(
                    [
                        os.environ.get("HIRELENS_TESSERACT", "tesseract"),
                        "stdin",
                        "stdout",
                        "-l",
                        os.getenv("HIRELENS_OCR_LANG", "eng"),
                    ],
                    input=pix.tobytes("png"),
                    capture_output=True,
                    check=True,
                    timeout=max(1, min(12, deadline - time.monotonic())),
                )
                guess = result.stdout.decode("utf8", errors="replace").strip()
                if sum(c.isalpha() for c in guess) > sum(c.isalpha() for c in text):
                    text = guess
                    recognized.append(str(page.number + 1))
            except (OSError, subprocess.SubprocessError):
                pass
        pages.append(text)
    return pages, recognized
