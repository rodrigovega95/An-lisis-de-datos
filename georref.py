import json
import pandas as pd

# Configuración de archivos
archivo_entrada = 'aglomerados_eph.json'
archivo_salida = 'aglomerados_7_y_31.csv'

# 1. Cargar el archivo GeoJSON
with open(archivo_entrada, 'r', encoding='utf-8') as f:
    data = json.load(f)

datos_filtrados = []

# 2. Recorrer los 'features' y filtrar
for feature in data['features']:
    props = feature['properties']
    
    # Obtenemos el código y lo convertimos a string por seguridad
    cod = str(props.get('eph_codagl', ''))
    
    # Usamos .lstrip('0') para que '07' y '7' sean tratados igual
    if cod.lstrip('0') in ['7', '31']:
        datos_filtrados.append(props)

# 3. Guardar en un CSV
if datos_filtrados:
    df = pd.DataFrame(datos_filtrados)
    df.to_csv(archivo_salida, index=False, encoding='utf-8')
    print(f"¡Listo! Se encontraron {len(df)} registros.")
    print(df[['eph_codagl', 'eph_aglome', 'nomprov']]) # Vista previa
else:
    print("No se encontraron aglomerados con esos códigos.")