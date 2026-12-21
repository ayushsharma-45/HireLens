"""Local entry point. Starts one API with a private in-memory workspace per tab."""

import os
import shutil
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "app"))


def main():
    import uvicorn

    if os.name == "nt" and not os.getenv("HIRELENS_TESSERACT"):
        path = (
            Path(os.getenv("ProgramFiles", r"C:\Program Files"))
            / "Tesseract-OCR"
            / "tesseract.exe"
        )
        if path.is_file():
            os.environ["HIRELENS_TESSERACT"] = str(path)
    if not shutil.which(os.getenv("HIRELENS_TESSERACT", "tesseract")):
        print(
            "OCR is optional. Install Tesseract for image-only PDFs. Searchable PDFs and DOCX work without it."
        )
    port = int(os.getenv("HIRELENS_PORT", "8000"))
    server = uvicorn.Server(uvicorn.Config("service:api", host="127.0.0.1", port=port))

    def show():
        while not server.started:
            time.sleep(0.2)
        url = f"http://127.0.0.1:{port}"
        print("HireLens is ready at " + url, flush=True)
        if "--no-browser" not in sys.argv:
            webbrowser.open(url)

    threading.Thread(target=show, daemon=True).start()
    server.run()
    if not server.started:
        sys.exit(1)


if __name__ == "__main__":
    main()
