"""Collects the minimal Tesseract runtime + fast language models (build step)."""
import os
import shutil
import sys
import urllib.request

import pefile

SRC = sys.argv[1] if len(sys.argv) > 1 else r"C:\Program Files\Tesseract-OCR"
HERE = os.path.dirname(os.path.abspath(__file__))
DST = os.path.join(HERE, "engine", "tesseract")
CACHE = os.path.join(HERE, "tessdata_fast_cache")
LANGS = ["eng", "spa", "chi_sim", "chi_tra", "kor", "jpn"]

shutil.rmtree(os.path.join(HERE, "engine"), ignore_errors=True)
os.makedirs(os.path.join(DST, "tessdata"))
os.makedirs(CACHE, exist_ok=True)

local = {f.lower(): f for f in os.listdir(SRC) if f.lower().endswith(".dll")}
need, todo = set(), ["tesseract.exe"]
while todo:
    name = todo.pop()
    pe = pefile.PE(os.path.join(SRC, name), fast_load=True)
    pe.parse_data_directories(directories=[
        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
    for attr in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
        for imp in getattr(pe, attr, []):
            dll = imp.dll.decode().lower()
            if dll in local and dll not in need:
                need.add(dll)
                todo.append(local[dll])
    pe.close()
shutil.copy2(os.path.join(SRC, "tesseract.exe"), DST)
for d in sorted(need):
    shutil.copy2(os.path.join(SRC, local[d]), DST)
# Debug-symbol-free copies (libtesseract ships with ~97 MB of debug info).
slim = os.path.join(HERE, "engine_slim")
if os.path.isdir(slim):
    for f in os.listdir(slim):
        if os.path.isfile(os.path.join(DST, f)):
            shutil.copy2(os.path.join(slim, f), os.path.join(DST, f))
            print("  slim:", f)
size = sum(os.path.getsize(os.path.join(DST, f)) for f in os.listdir(DST)
           if os.path.isfile(os.path.join(DST, f)))
print(f"engine: tesseract.exe + {len(need)} DLLs, {size / 2**20:.1f} MB")

for l in LANGS:
    c = os.path.join(CACHE, l + ".traineddata")
    if not os.path.isfile(c) or os.path.getsize(c) < 100000:
        print("  downloading", l)
        urllib.request.urlretrieve(
            f"https://github.com/tesseract-ocr/tessdata_fast/raw/main/{l}.traineddata", c)
    shutil.copy2(c, os.path.join(DST, "tessdata"))
print("language models:", ", ".join(LANGS))
