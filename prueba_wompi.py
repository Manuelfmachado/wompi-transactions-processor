"""
Procesador de transacciones para Wompi.
Lee un archivo JSONL de transacciones y genera un resumen agregado en Parquet.
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_transactions(path: str) -> pd.DataFrame:
    """Carga el archivo JSONL de transacciones."""
    if not Path(path).exists():
        raise FileNotFoundError(f"Archivo no encontrado: {path}")
    
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            if line.strip():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as e:
                    logger.warning(f"Error en línea {line_num}: {e}")
                    continue
    
    logger.info(f"Cargadas {len(records)} transacciones")
    return pd.DataFrame(records)


def extract_bin(row: pd.Series) -> Optional[str]:
    """
    Extrae los primeros 6 dígitos del BIN.
    Retorna None si no está disponible.
    """
    try:
        # Navego la estructura anidada del JSON
        bin_value = row["payment_method_type"]["extra"]["bin"]
        # Solo los primeros 6 dígitos
        return str(bin_value)[:6]
    except (KeyError, TypeError, AttributeError):
        return None


def extract_date(timestamp: str) -> Optional[str]:
    """
    Extrae solo el día (YYYY-MM-DD) del timestamp.
    """
    try:
        dt = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
        return dt.date().isoformat()
    except (ValueError, TypeError):
        return None


def process_transactions(input_path: str, output_path: str) -> None:
    """
    Proceso principal: lee transacciones, agrega y guarda el resultado.
    """
    # Cargar datos
    df = load_transactions(input_path)
    total = len(df)
    
    # Extraer campos necesarios
    logger.info("Procesando transacciones...")
    df["bin"] = df.apply(extract_bin, axis=1)
    df["day"] = df["created_at"].apply(extract_date)
    df["amount"] = df["amount_in_cents"].astype('int64')
    
    # Filtrar: solo aprobadas con BIN y fecha válidos
    df_approved = df[
        (df["status"].str.upper() == "APPROVED") & 
        df["bin"].notna() & 
        df["day"].notna()
    ].copy()
    
    approved = len(df_approved)
    logger.info(f"Transacciones aprobadas: {approved}/{total} ({approved/total*100:.1f}%)")
    
    # Agrupar por BIN y día
    summary = df_approved.groupby(["bin", "day"], as_index=False).agg(
        approved_count=("status", "count"),  # Cuento registros
        approved_amount=("amount", "sum")     # Sumo montos
    )
    
    summary["approved_amount"] = summary["approved_amount"].astype('int64')
    summary = summary.sort_values(["day", "bin"]).reset_index(drop=True)
    
    # Guardar resultado
    summary.to_parquet(output_path, index=False, engine='pyarrow')
    
    logger.info(f"✓ Resultado guardado: {output_path}")
    logger.info(f"  - {len(summary)} registros")
    logger.info(f"  - {summary['bin'].nunique()} BINs únicos")
    logger.info(f"  - {summary['day'].nunique()} días")


def main():
    """Punto de entrada del script."""
    parser = argparse.ArgumentParser(
        description="Procesa transacciones y genera resumen en Parquet")
    
    parser.add_argument(
        "--input", "-i", 
        required=True, 
        help="Archivo de entrada (JSONL)")
    
    parser.add_argument(
        "--output", "-o", 
        required=True,
        help="Archivo de salida (Parquet)")
    
    args = parser.parse_args()
    
    try:
        process_transactions(args.input, args.output)
        logger.info("✓ Proceso completado")
    except FileNotFoundError as e:
        logger.error(f"Error: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error inesperado: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()