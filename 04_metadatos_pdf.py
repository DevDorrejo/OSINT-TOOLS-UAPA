from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pypdf import PdfReader

from common import DOCUMENTS_DIR, RESULTS_DIR

def clean(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, dict):
        preferred = value.get("x-default")
        if preferred:
            return clean(preferred)
        return "; ".join(f"{k}: {clean(v)}" for k, v in value.items())
    if isinstance(value, (list, tuple, set)):
        return "; ".join(clean(item) for item in value if clean(item))
    return " ".join(str(value).split())

def get_regular(meta: Any, *keys: str) -> str:
    if not meta:
        return ""
    for key in keys:
        try:
            value = meta.get(key)
        except Exception:
            value = None
        if value:
            return clean(value)
    return ""

def main() -> None:
    pdfs = sorted(DOCUMENTS_DIR.glob("*.pdf"))
    if not pdfs:
        raise SystemExit(
            f"No hay PDFs en {DOCUMENTS_DIR}. Descárgalos con el script 03 "
            "o cópialos manualmente a esa carpeta."
        )

    rows = []
    timestamp = datetime.now(timezone.utc).isoformat()

    for index, path in enumerate(pdfs, start=1):
        print(f"[{index}/{len(pdfs)}] Analizando {path.name}")
        row = {
            "archivo": path.name,
            "autor": "",
            "software": "",
            "fecha": "",
            "organizacion": "",
            "titulo": "",
            "fuente_local": str(path),
            "fecha_analisis_utc": timestamp,
            "error": "",
        }
        try:
            reader = PdfReader(str(path))
            meta = reader.metadata

            author = clean(getattr(meta, "author", None)) if meta else ""
            creator = clean(getattr(meta, "creator", None)) if meta else ""
            producer = clean(getattr(meta, "producer", None)) if meta else ""
            title = clean(getattr(meta, "title", None)) if meta else ""
            creation = clean(getattr(meta, "creation_date", None)) if meta else ""
            modified = clean(getattr(meta, "modification_date", None)) if meta else ""

            organization = get_regular(
                meta, "/Company", "/Organization", "/Organisation", "/Org"
            )

            try:
                xmp = reader.xmp_metadata
            except Exception:
                xmp = None

            if xmp:
                if not author:
                    author = clean(getattr(xmp, "dc_creator", None))
                if not title:
                    title = clean(getattr(xmp, "dc_title", None))
                if not producer:
                    producer = clean(getattr(xmp, "pdf_producer", None))
                if not creation:
                    creation = clean(getattr(xmp, "xmp_create_date", None))
                if not organization:
                    organization = clean(getattr(xmp, "dc_publisher", None))

            software_parts = []
            if creator:
                software_parts.append(f"Creador: {creator}")
            if producer:
                software_parts.append(f"Productor: {producer}")

            row.update({
                "autor": author,
                "software": "; ".join(software_parts),
                "fecha": creation or modified,
                "organizacion": organization,
                "titulo": title,
            })
        except Exception as exc:
            row["error"] = str(exc)

        rows.append(row)

    path = RESULTS_DIR / "metadatos.csv"
    fields = [
        "archivo", "autor", "software", "fecha", "organizacion",
        "titulo", "fuente_local", "fecha_analisis_utc", "error"
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n[OK] Metadatos: {path}")
    print("[i] Algunos PDFs eliminan o no incluyen metadatos; los campos vacíos son válidos.")

if __name__ == "__main__":
    main()
