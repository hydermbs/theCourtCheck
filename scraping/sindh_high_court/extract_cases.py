from __future__ import annotations

import re
from calendar import monthrange
from datetime import date
from pathlib import Path
from typing import BinaryIO

import fitz  # type: ignore[import-untyped]
import pandas as pd

from ..adapter.request import Request



def _strip_source_suffix(line: str) -> str:
    return re.sub(r"\s+Source\s+https?://\S+.*$", "", line, flags=re.IGNORECASE).strip()


def _is_status_heading(line: str) -> bool:
    s = _strip_source_suffix(line)
    if len(s) < 12:
        return False
    if not s.startswith("FOR "):
        return False
    # Headings are uppercase words / punctuation (allow & and : from OCR)
    core = re.sub(r"[^A-Z\s&:.]", "", s)
    letters = re.sub(r"[^A-Z]", "", s)
    return len(letters) >= 10 and letters == letters.upper()


def _is_junk_line(line: str) -> bool:
    s = line.strip()
    if not s:
        return True
    low = s.lower()
    if "source" in low and "http" in low:
        return True
    if re.match(r"^--\s*\d+\s+of\s+\d+\s+--$", s, re.I):
        return True
    if re.match(r"^cont[:.]", low):
        return True
    if s in {"READER", "KARACHI"}:
        return True
    if "sindh service tribunal" in low:
        return True
    if low.startswith("before the ") or low.startswith("before:"):
        return True
    if "daily cause list" in low and "for " in low:
        return True
    if s in {"CHAIRMAN", "MEMBER"}:
        return True
    if re.match(r"^mr\.|^mrs\.|^ms\.", low) and "justice" in low:
        return True
    if re.match(r"^mr\.|^mrs\.|^ms\.", low) and "member" not in low and "vs." not in low:
        # Bench names like MR. IRFAN AHMAD — but avoid eating party lines
        if " vs." not in low and not re.search(r"\bno\.\s*[\dNIL]", low, re.I):
            return True
    # Page-only digit (PDF page break)
    if re.match(r"^\d{1,2}$", s) and len(s) <= 2:
        return True
    return False


_CASE_START = re.compile(
    r"^\s*(\d+)\.\s+(APPEAL\s+NO\.\s*\S+)(?:\s+(.*))?$",
    re.IGNORECASE,
)

_VS_SPLIT = re.compile(r"\s+VS\.\s+", re.IGNORECASE)

# Banner line: "DAILY CAUSE LIST FOR 16.04.2026" / "CAUSE LIST FOR 04.05.2026"
_CAUSE_LIST_DATE_DOT = re.compile(
    r"CAUSE\s+LIST(?:\s+FOR)?\s+(\d{1,2})\.(\d{1,2})\.(\d{4})",
    re.IGNORECASE,
)
# Filename: "Cause List of 16-04-2026.pdf"
_CAUSE_LIST_DATE_DASH_NAME = re.compile(
    r"(?:Cause\s+List\s+of\s+)?(\d{2})-(\d{2})-(\d{4})\.pdf\s*$",
    re.IGNORECASE,
)


def _iso_from_dmy(day: int, month: int, year: int) -> str | None:
    if not (1 <= month <= 12 and 1 <= year <= 9999):
        return None
    last = monthrange(year, month)[1]
    if not (1 <= day <= last):
        return None
    return date(year, month, day).isoformat()


class SindhHighCourt:
    def __init__(self, url: str):
        self.url = url
        self.request = Request(url)

    def extract_response(self):
        response = self.request.get(self.url)
        return response.json()

    def extract_pdf_names(self, response: dict):
        pdf_names = response.get("data") or []
        return [i["name"] for i in pdf_names if isinstance(i, dict) and i.get("name")]

    def create_pdf_url(self, pdf_name: str) -> str:
        return f"https://sstsindh.gov.pk/admin/upload/causelist/{pdf_name}"

    @staticmethod
    def pdf_text_from_bytes(data: bytes) -> str:
        with fitz.open(stream=data, filetype="pdf") as doc:
            parts: list[str] = []
            for page in doc:
                parts.append(page.get_text())
            return "\n".join(parts)

    @staticmethod
    def pdf_text_from_path(path: str) -> str:
        with fitz.open(path) as doc:
            parts: list[str] = []
            for page in doc:
                parts.append(page.get_text())
            return "\n".join(parts)

    def fetch_pdf_bytes(self, pdf_url: str) -> bytes:
        response = self.request.get(pdf_url)
        response.raise_for_status()
        return response.content

    @staticmethod
    def parse_cause_list_date_iso(text: str, *, source_pdf: str | None = None) -> str | None:
        """
        Return cause-list date as ``YYYY-MM-DD`` from banner text (``DD.MM.YYYY``)
        or from a ``Cause List of DD-MM-YYYY.pdf``-style file name.
        """
        head = text[:8000]
        m = _CAUSE_LIST_DATE_DOT.search(head)
        if m:
            d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            return _iso_from_dmy(d, mo, y)
        if source_pdf:
            m2 = _CAUSE_LIST_DATE_DASH_NAME.search(source_pdf.strip())
            if m2:
                d, mo, y = int(m2.group(1)), int(m2.group(2)), int(m2.group(3))
                return _iso_from_dmy(d, mo, y)
        return None

    def extract_cases_from_pdf(
        self,
        source: str | bytes | BinaryIO,
        *,
        source_pdf: str | None = None,
    ) -> list[dict]:
        """
        Parse a cause-list PDF (tribunal / Sindh appellate PDF layout).

        ``source`` may be a file path, raw PDF bytes, or a readable binary stream.
        ``source_pdf`` is optional (e.g. file name) to recover the list date if the
        banner is missing from extracted text.
        """
        if isinstance(source, str):
            text = self.pdf_text_from_path(source)
            hint = source_pdf or Path(source).name
        elif isinstance(source, bytes):
            text = self.pdf_text_from_bytes(source)
            hint = source_pdf
        else:
            text = self.pdf_text_from_bytes(source.read())
            hint = source_pdf

        cause_list_date = self.parse_cause_list_date_iso(text, source_pdf=hint)
        return self.parse_cause_list_text(
            text,
            cause_list_date=cause_list_date,
            source_pdf=hint,
        )

    @staticmethod
    def parse_cause_list_text(
        text: str,
        *,
        cause_list_date: str | None = None,
        source_pdf: str | None = None,
    ) -> list[dict]:
        if cause_list_date is None:
            cause_list_date = SindhHighCourt.parse_cause_list_date_iso(
                text, source_pdf=source_pdf
            )

        lines = [ln.rstrip() for ln in text.splitlines()]
        cases: list[dict] = []
        current_status = ""

        def next_nonempty(idx: int) -> int:
            while idx < len(lines) and not lines[idx].strip():
                idx += 1
            return idx

        i = 0
        while i < len(lines):
            raw = lines[i]
            ln = raw.strip()
            if not ln or _is_junk_line(ln):
                i += 1
                continue

            if _is_status_heading(ln):
                current_status = _strip_source_suffix(ln)
                i += 1
                continue

            m = _CASE_START.match(ln)
            if not m:
                i += 1
                continue

            sequence_number = m.group(1)
            case_number = m.group(2).strip()
            tail = (m.group(3) or "").strip()
            i += 1

            parties_line = tail
            if not parties_line or "VS." not in parties_line.upper():
                i = next_nonempty(i)
                if i < len(lines):
                    parties_line = lines[i].strip()
                    i += 1

            petitioner, respondent = "", ""
            if parties_line:
                parts = _VS_SPLIT.split(parties_line, maxsplit=1)
                petitioner = parts[0].strip() if parts else ""
                respondent = parts[1].strip() if len(parts) > 1 else ""

            detail_lines: list[str] = []
            while i < len(lines):
                nxt = lines[i].strip()
                if not nxt:
                    i += 1
                    continue
                if _is_junk_line(nxt):
                    i += 1
                    continue
                if _is_status_heading(nxt):
                    break
                if _CASE_START.match(nxt):
                    break
                detail_lines.append(nxt)
                i += 1

            advocates_blob = " ".join(detail_lines)
            advocates = SindhHighCourt._advocates_from_details(advocates_blob)

            row: dict = {
                "cause_list_date": cause_list_date,
                "status": current_status,
                "sequence_number": sequence_number,
                "case_number": case_number,
                "petitioner": petitioner,
                "respondent": respondent,
                "advocates": advocates,
                "detail_raw": advocates_blob,
            }
            if source_pdf is not None:
                row["source_pdf"] = source_pdf
            cases.append(row)

        return cases

    def extract_cases_for_pdf_name(self, pdf_name: str) -> list[dict]:
        """Download one causelist PDF by file name from the tribunal CDN and parse it."""
        url = self.create_pdf_url(pdf_name)
        data = self.fetch_pdf_bytes(url)
        text = self.pdf_text_from_bytes(data)
        cause_list_date = self.parse_cause_list_date_iso(text, source_pdf=pdf_name)
        return self.parse_cause_list_text(
            text,
            cause_list_date=cause_list_date,
            source_pdf=pdf_name,
        )

    @staticmethod
    def _advocates_from_details(blob: str) -> str:
        """Pull parenthetical segments that look like counsel (names, ADDL AG, IN PERSON)."""
        if not blob:
            return ""
        chunks: list[str] = []
        for m in re.finditer(r"\(([^)]+)\)", blob):
            inner = m.group(1).strip()
            if not inner:
                continue
            u = inner.upper()
            if any(
                x in u
                for x in (
                    "MR.",
                    "MRS.",
                    "MS.",
                    "M/S",
                    "BARRISTER",
                    "ADVOCATE",
                    "ADDL",
                    "A.G",
                    "AG)",
                    "IN PERSON",
                )
            ):
                chunks.append(inner)
            elif "NO." in u and "/" in inner and re.search(r"\bM\.?\s*A\.?\b", u):
                # Skip bare (M.A NO.12/2026) filing refs unless user wants them — omit
                continue
            elif u == "REMANDED":
                continue
        return " | ".join(chunks) if chunks else ""

    def convert_to_csv(self, cases: list[dict], output_path: str | Path = "cases_sindh.csv") -> Path:
        path = Path(output_path)
        df = pd.DataFrame(cases)
        df.to_csv(path, index=False)
        return path

    def main(self, output_path: str | Path = "cases_sindh.csv") -> Path:
        response = self.extract_response()
        pdf_names = self.extract_pdf_names(response)
        all_rows: list[dict] = []
        for pdf_name in pdf_names:
            cases = self.extract_cases_for_pdf_name(pdf_name)
            all_rows.extend(cases)
        path = self.convert_to_csv(all_rows, output_path)
        print(f"Wrote {path.resolve()} ({len(all_rows)} rows)")
        return path


if __name__ == "__main__":
    sindh_high_court = SindhHighCourt(
        "https://sstsindh.gov.pk/admin/api/causelist.php?action=getCauseList&start=0&noOfRecords=20&keyword="
    )
    sindh_high_court.main()