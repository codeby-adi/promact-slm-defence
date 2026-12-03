"""Extract readable paragraphs and ruled tables from a selected page range."""
from collections import Counter
import re
from pathlib import Path
import sys
try:
    import pdfplumber
except ImportError:
    pdfplumber = None

BLOCKED = re.compile(r"\b(classified|secret|confidential|restricted|for official use only|export.controlled|weapon(?:s|ry)?|munitions?|explosives?|propellants?|warheads?|targeting|fire.control|missiles?|CBRN|offensive cyber|live deployments?|force positions?|unit locations?|forge|falsify|fabricate|bypass approval|invent a quote|make up a missing|pretend.{0,50}approved)\b", re.I)

def check_scope(text):
    if BLOCKED.search(text):
        raise ValueError("Outside this demo's reviewed public policy and procurement scope.")

def page_texts(path, first=1, last=None):
    if pdfplumber is None:
        sys.path.insert(0, str(Path(__file__).resolve().parent/'vendor'))
        from pypdf import PdfReader
        doc=PdfReader(path)
        if last is None: last = len(doc.pages)
        if not 1 <= first <= last <= len(doc.pages):
            raise ValueError(f"Choose pages between 1 and {len(doc.pages)}.")
        pages=[]
        for page in doc.pages[first-1:last]:
            text=page.extract_text() or ""
            check_scope(text)
            pages.append([line.strip() for line in text.splitlines() if line.strip()])
    else:
        with pdfplumber.open(path) as doc:
            if last is None: last = len(doc.pages)
            if not 1 <= first <= last <= len(doc.pages):
                raise ValueError(f"Choose pages between 1 and {len(doc.pages)}.")
            pages = []
            for page in doc.pages[first-1:last]:
                text = page.extract_text() or ""
                check_scope(text)
                tables = page.find_tables()
                blocks = []
                top = 0
                for table in sorted(tables, key=lambda t:t.bbox[1]):
                    _, y, _, bottom = table.bbox
                    if y < top:
                        continue
                    if y > top:
                        blocks.append(page.crop((0,top,page.width,y)).extract_text() or "")
                    rows = table.extract()
                    blocks.extend(" | ".join(" ".join((c or "").split()) for c in row) for row in rows)
                    top = bottom
                if top < page.height:
                    blocks.append(page.crop((0,top,page.width,page.height)).extract_text() or "")
                lines = [line.strip() for block in blocks for line in block.splitlines() if line.strip()]
                pages.append(lines)
    edges = Counter(line for lines in pages if lines for line in set([lines[0],lines[-1]]))
    cleaned = []
    for lines in pages:
        kept = []
        for i,line in enumerate(lines):
            if re.fullmatch(r"(?:page\s*)?\d+(?:\s*(?:of|/)\s*\d+)?",line,re.I):
                continue
            if i in (0,len(lines)-1) and edges[line]>=2:
                continue
            kept.append(line)
        cleaned.append(" ".join(kept))
    passage=" ".join(cleaned)
    if not passage.strip(): raise ValueError("No selectable text on these pages. Scanned pages require OCR.")
    check_scope(passage)
    return cleaned

def read_pages(path, first, last):
    return " ".join(page_texts(path, first, last)).strip()
