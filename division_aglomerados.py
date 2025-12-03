import pandas as pd
import os

# Archivo de entrada (el procesado en el paso anterior)
INPUT_FILE = "eph_procesada_analisis.csv"

# Diccionario de nombres para que los archivos queden bien etiquetados
# Fuente: PDF Diseño de Registro, Pág 6 y 18.
NOMBRES_AGLOMERADOS = {
    6: "Gran_Parana",
    7: "Posadas",
    31: "Ushuaia_RioGrande"
}

print(f"Leyendo {INPUT_FILE}...")

try:
    df = pd.read_csv(INPUT_FILE)

    # Obtenemos la lista de aglomerados presentes en el archivo
    aglomerados_encontrados = df['AGLOMERADO'].unique()

    print(f"Se encontraron datos de los siguientes aglomerados: {aglomerados_encontrados}")

    for aglo_cod in aglomerados_encontrados:
        # 1. Filtramos los datos solo para este aglomerado
        df_aglo = df[df['AGLOMERADO'] == aglo_cod]
        
        # 2. Buscamos el nombre legible (o usamos 'Aglo_XX' si no está en la lista)
        nombre_ciudad = NOMBRES_AGLOMERADOS.get(aglo_cod, f"Aglo_{aglo_cod}")
        
        # 3. Definimos el nombre del archivo de salida
        output_name = f"eph_{nombre_ciudad}_{aglo_cod}.csv"
        
        # 4. Guardamos
        df_aglo.to_csv(output_name, index=False)
        
        print(f"--> Guardado: {output_name} ({len(df_aglo):,} registros)")

    print("\n¡División completada! Ahora tienes un archivo CSV individual por cada ciudad.")

except FileNotFoundError:
    print(f"Error: No se encontró el archivo {INPUT_FILE}. Asegúrate de que esté en la misma carpeta.")
except Exception as e:
    print(f"Ocurrió un error: {e}")