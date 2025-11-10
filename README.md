# Procesador de Transacciones - Reto Wompi

Script en Python para generar una vista agregada de transacciones de tarjeta a partir de un archivo JSONL.

## Descripción

Este proyecto procesa un archivo de transacciones (`transactions_50k.jsonl`) y genera un resumen agregado por BIN (Bank Identification Number) y fecha, calculando:

- **Cantidad de transacciones aprobadas** por BIN y día
- **Monto total aprobado** por BIN y día

El resultado se guarda en formato **Parquet** para análisis eficiente.

## Instalación

### Requisitos previos
- Python 3.8 o superior
- pip

### Pasos de instalación

1. Clonar el repositorio:
```bash
git clone <url-del-repositorio>
cd <nombre-del-repositorio>
```

2. Instalar dependencias:
```bash
pip install -r requirements.txt
```

## Uso

Ejecutar el script con los parámetros de entrada y salida:

```bash
python prueba_wompi.py --input transactions_50k.jsonl --output resultado.parquet
```

### Parámetros

- `--input` o `-i`: Ruta al archivo de entrada en formato JSONL (requerido)
- `--output` o `-o`: Ruta al archivo de salida en formato Parquet (requerido)

### Ejemplo

```bash
python prueba_wompi.py -i transactions_50k.jsonl -o transacciones_agregadas.parquet
```

## Estructura del Archivo de Salida

El archivo Parquet generado contiene las siguientes columnas:

| Columna | Tipo | Descripción |
|---------|------|-------------|
| `bin` | string | Primeros 6 dígitos del número de tarjeta |
| `day` | string | Fecha de la transacción (YYYY-MM-DD) |
| `approved_count` | int64 | Cantidad de transacciones aprobadas |
| `approved_amount` | int64 | Monto total aprobado en centavos |

### Ejemplo de datos de salida:

```
bin     day         approved_count  approved_amount
450668  2024-07-03  125            645823400
512069  2024-04-01  98             523147800
```

## Supuestos y Decisiones

### 1. Transacciones aprobadas
- Se consideran aprobadas solo las transacciones con `status = "APPROVED"` (case-insensitive)

### 2. Extracción del BIN
- Se extraen los primeros 6 dígitos del campo `payment_method_type.extra.bin`
- Transacciones sin BIN válido se excluyen del resultado

### 3. Formato de fecha
- Se procesa el campo `created_at` en formato `YYYY-MM-DD HH:MM:SS`
- Se extrae solo la fecha (día) en formato `YYYY-MM-DD`
- Transacciones sin fecha válida se excluyen del resultado

### 4. Montos
- Los montos se mantienen en **centavos** (`amount_in_cents`) como enteros de 64 bits
- No se realiza conversión a unidades monetarias

### 5. Idempotencia
- El script es **idempotente**: ejecutarlo múltiples veces con los mismos datos produce el mismo resultado
- No hay componentes aleatorios ni dependientes de fecha/hora de ejecución

### 6. Manejo de errores
- Registros con formato inválido se omiten y se registran en los logs
- El proceso continúa aunque haya registros problemáticos

## Validación del Resultado

Para verificar el archivo generado, puedes usar Python:

```python
import pandas as pd

# Leer el archivo
df = pd.read_parquet('resultado.parquet')

# Ver primeras filas
print(df.head())

# Estadísticas básicas
print(f"Total de registros: {len(df)}")
print(f"BINs únicos: {df['bin'].nunique()}")
print(f"Días procesados: {df['day'].nunique()}")
```

## Dependencias

- **pandas** (2.2.2): Procesamiento y análisis de datos
- **pyarrow** (17.0.0): Lectura/escritura de archivos Parquet

Ver `requirements.txt` para la lista completa.

## Estructura del Proyecto

```
.
├── prueba_wompi.py          # Script principal
├── transactions_50k.jsonl    # Archivo de entrada (50k transacciones)
├── requirements.txt          # Dependencias del proyecto
└── README.md                 # Este archivo
```

## Licencia

Este proyecto fue desarrollado como parte de una prueba técnica.