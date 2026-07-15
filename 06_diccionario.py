from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

from common import ORGANIZATION, RESULTS_DIR

CATEGORIES = {
    "nombres": [
        "Direccion General de Impuestos Internos",
        "GrupoAD",
        "DGII",
        "Impuestos Internos",
    ],
    "servicios": [
        "Oficina Virtual",
        "Registro Nacional de Contribuyentes",
        "Comprobantes Fiscales",
        "Facturacion Electronica",
        "Consultas",
        "Transparencia",
        "Buzon Digital",
        "Centro de Contacto",
        "Declaracion",
        "Pago de Impuestos",
        "Vehiculos de Motor",
    ],
    "ciudades": [
        "Santo Domingo",
        "Distrito Nacional",
        "Gascue",
        "Santiago",
        "La Vega",
        "Puerto Plata",
        "San Cristobal",
        "San Pedro de Macoris",
    ],
    "siglas": [
        "DGII", "RNC", "ITBIS", "IPI", "NCF", "eNCF", "OFV", "RST",
    ],
}

def normalize_term(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    normalized = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    normalized = re.sub(r"[^A-Za-z0-9]+", "", normalized)
    return normalized.strip()

def main() -> None:
    rows = []
    words: set[str] = set()

    for category, terms in CATEGORIES.items():
        for term in terms:
            variants = {
                term.strip(),
                normalize_term(term),
                normalize_term(term).lower(),
            }
            for variant in variants:
                if len(variant) >= 3:
                    words.add(variant)
                    rows.append({"categoria": category, "termino": variant})

    txt_path = RESULTS_DIR / "diccionario.txt"
    txt_path.write_text("\n".join(sorted(words, key=str.lower)) + "\n", encoding="utf-8")

    csv_path = RESULTS_DIR / "diccionario_categorias.csv"
    unique_rows = {
        (row["categoria"], row["termino"]): row for row in rows
    }
    with csv_path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=["categoria", "termino"])
        writer.writeheader()
        writer.writerows(sorted(
            unique_rows.values(),
            key=lambda row: (row["categoria"], row["termino"].lower())
        ))

    print(f"[OK] Diccionario: {txt_path}")
    print(f"[OK] Clasificación de términos: {csv_path}")
    print(
        "[i] El archivo contiene palabras institucionales simples. "
        "No genera contraseñas, mutaciones ni combinaciones para ataques."
    )

if __name__ == "__main__":
    main()
