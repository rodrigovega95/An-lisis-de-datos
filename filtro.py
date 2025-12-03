import pandas as pd
import glob
import os

# ==============================================================================
# 1. Configuración y Definición de Variables
# ==============================================================================

# **PATRONES DE ARCHIVOS:** Busca archivos con formato T[1-4][00-99].xlsx o .xls
FILE_PATTERNS = ["T[1-4]??.xlsx", "T[1-4]??.xls"]

# Aglomerados a mantener: 07 (Paraná) y 31 (Río Grande)
AGLOMERADOS_FILTRO = [7, 31]

# NOTA: Ya no definimos COLUMNAS_A_MANTENER porque cargaremos TODO.

# Lista para almacenar los DataFrames filtrados de cada archivo
all_filtered_dfs = []

# ==============================================================================
# 2. Carga, Selección y Filtrado de Múltiples Archivos
# ==============================================================================

archivos_a_procesar = []
# Buscar archivos que coincidan con CUALQUIERA de los patrones
for pattern in FILE_PATTERNS:
    archivos_a_procesar.extend(glob.glob(pattern))

if not archivos_a_procesar:
    print(f"\n--- ALERTA ---")
    print(f"No se encontraron archivos que coincidan con los patrones {FILE_PATTERNS} en esta carpeta.")
else:
    print(f"Se encontraron {len(archivos_a_procesar)} archivos (.xlsx y .xls) para procesar.")

    try:
        # ** Bucle principal para procesar cada archivo **
        for i, archivo in enumerate(archivos_a_procesar):
            print(f"\n[{i+1}/{len(archivos_a_procesar)}] Procesando: {os.path.basename(archivo)}...")

            # 1. Cargar el Excel COMPLETO.
            # Al quitar 'usecols', Pandas carga todas las columnas automáticamente.
            df = pd.read_excel(archivo)

            # Verificamos que la columna AGLOMERADO exista antes de filtrar
            if 'AGLOMERADO' in df.columns:
                
                # 2. Convertir la columna AGLOMERADO a numérico para asegurar el filtrado correcto.
                df['AGLOMERADO'] = pd.to_numeric(df['AGLOMERADO'], errors='coerce').astype('Int64')

                # 3. Filtrar el DataFrame para mantener solo los aglomerados definidos.
                df_filtrado = df[df['AGLOMERADO'].isin(AGLOMERADOS_FILTRO)].copy()

                # 4. Agregar el DataFrame filtrado a la lista
                all_filtered_dfs.append(df_filtrado)
                
                print(f"   -> Registros filtrados de este archivo: {len(df_filtrado):,}")
            else:
                print(f"   ERROR: El archivo {archivo} no tiene la columna 'AGLOMERADO'. Se omitirá.")


        # ==============================================================================
        # 3. Consolidación y Guardado
        # ==============================================================================

        if all_filtered_dfs:
            print("\n--- Consolidando todos los archivos ---")
            
            # 5. Concatenar todos los DataFrames filtrados en uno solo
            df_final = pd.concat(all_filtered_dfs, ignore_index=True)

            print(f"Registros totales cargados (combinados): {len(df_final):,}")
            print(f"Cantidad de columnas por registro: {len(df_final.columns)}")

            # Guardar el DataFrame final consolidado en un único archivo CSV
            NOMBRE_SALIDA = "eph_consolidada_07_31_full.csv"
            df_final.to_csv(NOMBRE_SALIDA, index=False)
            print(f"\nArchivo FINAL guardado exitosamente como: {NOMBRE_SALIDA}")
        else:
            print("\nNo se pudo consolidar el archivo. Revisa el error de carga anterior o si los filtros dejaron 0 resultados.")


    except ImportError as e:
        print(f"\n--- ERROR DE LIBRERÍA ---")
        print(f"Falta librería: {e}")
        print("Ejecuta: pip install openpyxl xlrd")
    except Exception as e:
        print(f"\n--- ERROR GENERAL ---")
        print(f"Mensaje de error: {e}")
