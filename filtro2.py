import pandas as pd

# Nombre del archivo consolidado que creaste anteriormente
INPUT_FILE = "eph_consolidada_07_31_full.csv"
OUTPUT_FILE = "eph_procesada_analisis.csv"

# Definimos las columnas exactas basadas en el PDF
COLUMNAS_ANALISIS = [
    # Identificación temporal y geográfica
    'ANO4', 'TRIMESTRE', 'AGLOMERADO',
    
    # Identificación del registro (opcional, pero útil para verificaciones)
    'CODUSU', 'NRO_HOGAR', 'COMPONENTE',
    
    # Demográficas
    'CH04',  # Sexo
    'CH06',  # Edad
    
    # Laborales (Claves para Tasas)
    'ESTADO',    # Condición de actividad (Ocupado, Desocupado, Inactivo)
    'CAT_OCUP',  # Categoría (Asalariado, Cta Propia, etc.)
    
    # Ingresos
    'P21',   # Ingreso ocupación principal
    'P47T',  # Ingreso total individual
    'ITF',   # Ingreso total familiar
    'IPCF',  # Ingreso per cápita familiar
    
    # Ponderadores (Claves para expandir la muestra a población)
    'PONDERA', # General
    'PONDII',  # Para ingreso total individual
    'PONDIIO'  # Para ingreso ocupación principal
]

print("Cargando archivo consolidado...")

try:
    # Cargamos el dataframe completo
    df = pd.read_csv(INPUT_FILE)
    
    # Verificamos qué columnas de las deseadas están realmente en el archivo
    # (Por si alguna versión antigua de la EPH cambia de nombre, aunque estas son estándar)
    cols_existentes = [c for c in COLUMNAS_ANALISIS if c in df.columns]
    cols_faltantes = [c for c in COLUMNAS_ANALISIS if c not in df.columns]
    
    if cols_faltantes:
        print(f"ATENCIÓN: Las siguientes columnas no se encontraron y se omitirán: {cols_faltantes}")
    
    # Filtramos
    df_lite = df[cols_existentes].copy()
    
    print(f"Registros procesados: {len(df_lite)}")
    print(f"Columnas seleccionadas: {len(df_lite.columns)}")
    
    # Guardamos el archivo ligero
    df_lite.to_csv(OUTPUT_FILE, index=False)
    
    print(f"\n¡Éxito! Archivo guardado como: {OUTPUT_FILE}")
    print("Este es el archivo que debes usar para calcular las tasas y gráficos.")
    print("\nPrimeras 5 filas:")
    print(df_lite.head())

except FileNotFoundError:
    print(f"Error: No se encuentra el archivo {INPUT_FILE}. Asegúrate de haber ejecutado el paso anterior.")
except Exception as e:
    print(f"Ocurrió un error inesperado: {e}")