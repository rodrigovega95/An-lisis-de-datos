# import pandas as pd
# import geopandas as gpd
# import json
# import matplotlib.pyplot as plt

# # =============================================================================
# # 1. CONFIGURACIÓN Y CARGA DE DATOS
# # =============================================================================
# FILE_USHUAIA = 'eph_Ushuaia_RioGrande_31.csv'
# FILE_POSADAS = 'eph_Posadas_7.csv'
# FILE_JSON_MAPA = 'aglomerados_eph.json'

# # NOMBRE EXACTO DE TU ARCHIVO EXCEL
# FILE_INFLACION = 'Inflación Y Deflación.xlsx' 
# SHEET_NAME = 'Hoja 1' # Nombre de la pestaña en el Excel

# YEARS = [2017, 2024]

# print("Cargando datos...")

# # Cargar EPH
# df_ush = pd.read_csv(FILE_USHUAIA)
# df_pos = pd.read_csv(FILE_POSADAS)
# df = pd.concat([df_ush, df_pos])

# # Filtrar años de interés en la EPH
# df = df[df['ANO4'].isin(YEARS)]

# # --- CAMBIO CLAVE: CARGA DE EXCEL ---
# print(f"Leyendo archivo Excel: {FILE_INFLACION}...")
# # header=4 le dice que salte las primeras 4 filas vacías y use la 5ta como títulos
# df_inf = pd.read_excel(FILE_INFLACION, sheet_name=SHEET_NAME, header=4)

# # Renombramos las columnas del Excel para que coincidan con la EPH
# # En tu archivo las columnas son "Año" y "Trimestre"
# df_inf = df_inf.rename(columns={
#     'Año': 'ANO4',
#     'Trimestre': 'TRIMESTRE'
#     # 'Deflactor' ya se llama así, no hace falta renombrar si está escrito igual
# })

# # Limpieza: Eliminar filas que estén totalmente vacías (por si acaso lee filas extra)
# df_inf = df_inf.dropna(subset=['ANO4', 'TRIMESTRE', 'Deflactor'])

# # Convertir a Enteros para asegurar que el cruce (merge) funcione bien
# df_inf['ANO4'] = df_inf['ANO4'].astype(int)
# df_inf['TRIMESTRE'] = df_inf['TRIMESTRE'].astype(int)

# # Unir EPH con Inflación
# print("Uniendo datos de inflación...")
# df = pd.merge(df, df_inf[['ANO4', 'TRIMESTRE', 'Deflactor']], on=['ANO4', 'TRIMESTRE'], how='inner')

# # Verificar si se perdieron datos
# if df.empty:
#     print("¡ERROR! El cruce de datos quedó vacío. Verifica que los Años y Trimestres coincidan.")
# else:
#     print(f"Datos unidos correctamente. Filas totales: {len(df)}")

# # =============================================================================
# # 2. CÁLCULO DE INGRESO REAL (+65 AÑOS)
# # =============================================================================
# print("Calculando ingresos reales para población +65...")

# # Filtro Edad: +65
# df_65 = df[df['CH06'] >= 65].copy()

# # Cálculo Ingreso Real
# df_65['P47T_Real'] = df_65['P47T'] * (df_65['Deflactor'] / 100)

# def weighted_mean_real(x):
#     d = x['P47T_Real']
#     w = x['PONDII']
#     mask = d > -1 
#     if mask.sum() == 0: return 0
#     return (d[mask] * w[mask]).sum() / w[mask].sum()

# # Agrupar
# # include_groups=False evita el warning futuro de pandas
# stats = df_65.groupby(['AGLOMERADO', 'ANO4']).apply(weighted_mean_real, include_groups=False).reset_index(name='Ingreso_Real_Promedio')

# # Calcular cambio porcentual
# stats_pivot = stats.pivot(index='AGLOMERADO', columns='ANO4', values='Ingreso_Real_Promedio')

# # Verificar que existan las columnas 2017 y 2024 antes de calcular
# if 2017 in stats_pivot.columns and 2024 in stats_pivot.columns:
#     stats_pivot['Change_Pct'] = ((stats_pivot[2024] - stats_pivot[2017]) / stats_pivot[2017]) * 100
#     print("\n--- Estadísticas Calculadas (Ingreso Real) ---")
#     print(stats_pivot)
# else:
#     print("\nError: Faltan datos de 2017 o 2024 en el resultado final.")
#     print("Columnas disponibles:", stats_pivot.columns)
#     # Asignamos 0 temporalmente para que no rompa el gráfico
#     stats_pivot['Change_Pct'] = 0 

# # =============================================================================
# # 3. PREPARACIÓN DE MAPAS
# # =============================================================================
# print("Generando mapas...")
# with open(FILE_JSON_MAPA) as f:
#     geojson_data = json.load(f)

# gdf = gpd.GeoDataFrame.from_features(geojson_data['features'])
# gdf['AGLOMERADO'] = gdf['eph_codagl'].astype(int)

# def generar_mapa(agglomerate_id, agglomerate_name, filename, zoom=False):
#     # Filtrar datos locales
#     local_stats = stats[stats['AGLOMERADO'] == agglomerate_id]
#     local_gdf = gdf[gdf['AGLOMERADO'] == agglomerate_id].copy()
    
#     # Obtener cambio porcentual de forma segura
#     if agglomerate_id in stats_pivot.index:
#         change_pct = stats_pivot.loc[agglomerate_id, 'Change_Pct']
#     else:
#         change_pct = 0
        
#     trend_str = "Caída" if change_pct < 0 else "Suba"
    
#     if zoom:
#         local_gdf = local_gdf.explode(index_parts=False).reset_index(drop=True)
#         threshold_y = 4000000 
#         local_gdf['City'] = local_gdf.geometry.centroid.y.apply(lambda y: 'Rio Grande' if y > threshold_y else 'Ushuaia')
#         rows, cols = 2, 2
#         figsize = (12, 10)
#     else:
#         local_gdf['City'] = agglomerate_name
#         rows, cols = 1, 2
#         figsize = (14, 7)

#     fig, axes = plt.subplots(rows, cols, figsize=figsize)
    
#     # Escala de colores
#     if not local_stats.empty:
#         all_vals = local_stats['Ingreso_Real_Promedio'].values
#         vmin, vmax = min(all_vals)*0.9, max(all_vals)*1.1
#     else:
#         vmin, vmax = 0, 1

#     sm = plt.cm.ScalarMappable(cmap='Blues', norm=plt.Normalize(vmin=vmin, vmax=vmax))
#     sm._A = []

#     cities = local_gdf['City'].unique() if zoom else [agglomerate_name]
    
#     for i, city in enumerate(cities):
#         city_geom = local_gdf[local_gdf['City'] == city]
        
#         for j, year in enumerate(YEARS):
#             if zoom: ax = axes[i, j]
#             else: ax = axes[j]
            
#             val_row = local_stats[local_stats['ANO4'] == year]
#             val = val_row['Ingreso_Real_Promedio'].values[0] if not val_row.empty else 0
            
#             city_geom.plot(ax=ax, color=plt.cm.Blues((val - vmin)/(vmax - vmin + 0.00001)), edgecolor='black')
            
#             ax.text(0.5, -0.1 if zoom else 0.5, 
#                     f"${val:,.0f}", 
#                     transform=ax.transAxes if zoom else ax.transData, 
#                     ha='center', va='center', 
#                     fontsize=14, fontweight='bold',
#                     bbox=dict(facecolor='white', alpha=0.9, edgecolor='gray', boxstyle='round'))

#             if zoom:
#                 if i == 0: ax.set_title(f"Año {year}", fontsize=14)
#                 if j == 0: ax.set_ylabel(city, fontsize=14, rotation=90, labelpad=20)
#                 ax.axis('off')
#             else:
#                 ax.set_title(f"Año {year}", fontsize=16)
#                 ax.axis('off')

#     cbar_ax = fig.add_axes([0.15, 0.05, 0.7, 0.03])
#     cbar = fig.colorbar(sm, cax=cbar_ax, orientation='horizontal')
#     cbar.set_label('Ingreso Real Promedio (Pesos Constantes)', fontsize=12)

#     plt.suptitle(f"Ingreso Real Promedio (+65): {agglomerate_name}\n{trend_str} del {abs(change_pct):.1f}% entre {YEARS[0]} y {YEARS[1]}", 
#                  fontsize=18, y=0.95)
    
#     plt.subplots_adjust(bottom=0.15)
#     if zoom: plt.subplots_adjust(top=0.88, bottom=0.15)
    
#     print(f"Guardando gráfico: {filename}")
#     plt.savefig(filename)
#     plt.close()

# # Ejecución
# generar_mapa(7, 'Posadas', 'mapa_posadas_65plus_real.png')
# generar_mapa(31, 'Ushuaia - Rio Grande', 'mapa_ushuaia_65plus_real_zoom.png', zoom=True)

# print("¡Proceso terminado!")

import pandas as pd
import geopandas as gpd
import json
import matplotlib.pyplot as plt

# =============================================================================
# 1. CONFIGURACIÓN
# =============================================================================
FILE_USHUAIA = 'eph_Ushuaia_RioGrande_31.csv'
FILE_POSADAS = 'eph_Posadas_7.csv'
FILE_JSON_MAPA = 'aglomerados_eph.json'
FILE_INFLACION = 'Inflación Y Deflación.xlsx' 
SHEET_NAME = 'Hoja 1' 

YEARS = [2017, 2024]

print(">>> Cargando datos de EPH...")

# 1. Cargar y Unir EPH
df_ush = pd.read_csv(FILE_USHUAIA)
df_pos = pd.read_csv(FILE_POSADAS)
df = pd.concat([df_ush, df_pos])

# Filtramos años de interés (para aligerar el proceso)
df = df[df['ANO4'].isin(YEARS)]

# =============================================================================
# 2. CARGA ROBUSTA DE INFLACIÓN (LA CORRECCIÓN)
# =============================================================================
print(f">>> Leyendo archivo Excel: {FILE_INFLACION}...")

# header=4 indica que el título está en la fila 5 (índice 4)
# Ajusta este número si tu Excel cambia (ej. header=0 si borras las filas vacías)
df_inf = pd.read_excel(FILE_INFLACION, sheet_name=SHEET_NAME, header=4)

# Renombrar columnas para estandarizar
# Si la columna ya se llama 'ANO4' o 'TRIMESTRE' en tu Excel, ajusta este diccionario
df_inf = df_inf.rename(columns={
    'Año': 'ANO4',
    'Trimestre': 'TRIMESTRE'
})

print("   Limpiando datos de inflación...")

# --- CORRECCIÓN CLAVE ---
# Convertimos a numérico forzando errores. 
# Si hay una celda que dice "Año" o está vacía, se convierte en NaN (Not a Number)
df_inf['ANO4'] = pd.to_numeric(df_inf['ANO4'], errors='coerce')
df_inf['TRIMESTRE'] = pd.to_numeric(df_inf['TRIMESTRE'], errors='coerce')
df_inf['Deflactor'] = pd.to_numeric(df_inf['Deflactor'], errors='coerce')

# Eliminamos las filas que no tienen datos válidos (las que quedaron como NaN)
df_inf = df_inf.dropna(subset=['ANO4', 'TRIMESTRE', 'Deflactor'])

# Ahora sí podemos convertir a entero sin miedo a errores
df_inf['ANO4'] = df_inf['ANO4'].astype(int)
df_inf['TRIMESTRE'] = df_inf['TRIMESTRE'].astype(int)

# Unir EPH con Inflación
print(">>> Uniendo tablas...")
df = pd.merge(df, df_inf[['ANO4', 'TRIMESTRE', 'Deflactor']], on=['ANO4', 'TRIMESTRE'], how='inner')

print(f"   Filas después de unir: {len(df)}")

# =============================================================================
# 3. CÁLCULO DE INGRESO REAL (+65 AÑOS)
# =============================================================================
print(">>> Calculando métricas +65 años...")

df_65 = df[df['CH06'] >= 65].copy()

# Cálculo Ingreso Real: (Nominal * Deflactor) / 100
df_65['P47T_Real'] = df_65['P47T'] * (df_65['Deflactor'] / 100)

def weighted_mean_real(x):
    d = x['P47T_Real']
    w = x['PONDII']
    mask = d > -1 
    if mask.sum() == 0: return 0
    return (d[mask] * w[mask]).sum() / w[mask].sum()

# Agrupar y calcular
# include_groups=False es para versiones nuevas de pandas
try:
    stats = df_65.groupby(['AGLOMERADO', 'ANO4']).apply(weighted_mean_real, include_groups=False).reset_index(name='Ingreso_Real_Promedio')
except TypeError:
    # Soporte para versiones viejas de pandas
    stats = df_65.groupby(['AGLOMERADO', 'ANO4']).apply(weighted_mean_real).reset_index(name='Ingreso_Real_Promedio')

# Tabla pivote para calcular variaciones
stats_pivot = stats.pivot(index='AGLOMERADO', columns='ANO4', values='Ingreso_Real_Promedio')

if 2017 in stats_pivot.columns and 2024 in stats_pivot.columns:
    stats_pivot['Change_Pct'] = ((stats_pivot[2024] - stats_pivot[2017]) / stats_pivot[2017]) * 100
    print("\n--- Estadísticas Finales ---")
    print(stats_pivot)
else:
    stats_pivot['Change_Pct'] = 0 # Valor default si faltan datos

# =============================================================================
# 4. GENERACIÓN DE MAPAS
# =============================================================================
print(">>> Generando mapas...")

# --- CORRECCIÓN AQUÍ ---
with open(FILE_JSON_MAPA, encoding='utf-8') as f:
    geojson_data = json.load(f)

gdf = gpd.GeoDataFrame.from_features(geojson_data['features'])
gdf['AGLOMERADO'] = gdf['eph_codagl'].astype(int)

def generar_mapa(agglomerate_id, agglomerate_name, filename, zoom=False):
    local_stats = stats[stats['AGLOMERADO'] == agglomerate_id]
    local_gdf = gdf[gdf['AGLOMERADO'] == agglomerate_id].copy()
    
    # Obtener cambio %
    change_pct = stats_pivot.loc[agglomerate_id, 'Change_Pct'] if agglomerate_id in stats_pivot.index else 0
    trend_str = "Caída" if change_pct < 0 else "Suba"
    
    # Configuración Zoom
    if zoom:
        local_gdf = local_gdf.explode(index_parts=False).reset_index(drop=True)
        # Separar Rio Grande (Norte) de Ushuaia (Sur)
        threshold_y = 4000000 
        local_gdf['City'] = local_gdf.geometry.centroid.y.apply(lambda y: 'Rio Grande' if y > threshold_y else 'Ushuaia')
        rows, cols, figsize = 2, 2, (12, 10)
    else:
        local_gdf['City'] = agglomerate_name
        rows, cols, figsize = 1, 2, (14, 7)

    fig, axes = plt.subplots(rows, cols, figsize=figsize)
    
    # Escala de colores dinámica local
    if not local_stats.empty:
        vals = local_stats['Ingreso_Real_Promedio'].values
        vmin, vmax = min(vals)*0.9, max(vals)*1.1
    else:
        vmin, vmax = 0, 1

    sm = plt.cm.ScalarMappable(cmap='Blues', norm=plt.Normalize(vmin=vmin, vmax=vmax))
    sm._A = []

    cities = local_gdf['City'].unique() if zoom else [agglomerate_name]
    
    for i, city in enumerate(cities):
        city_geom = local_gdf[local_gdf['City'] == city]
        for j, year in enumerate(YEARS):
            ax = axes[i, j] if zoom else axes[j]
            
            # Obtener valor
            val_row = local_stats[local_stats['ANO4'] == year]
            val = val_row['Ingreso_Real_Promedio'].values[0] if not val_row.empty else 0
            
            # Dibujar
            city_geom.plot(ax=ax, color=plt.cm.Blues((val - vmin)/(vmax - vmin + 1e-5)), edgecolor='black')
            
            # Texto
            ax.text(0.5, -0.1 if zoom else 0.5, 
                    f"${val:,.0f}", 
                    transform=ax.transAxes if zoom else ax.transData, 
                    ha='center', va='center', fontsize=14, fontweight='bold',
                    bbox=dict(facecolor='white', alpha=0.9, edgecolor='gray', boxstyle='round'))

            if zoom:
                if i == 0: ax.set_title(f"Año {year}", fontsize=14)
                if j == 0: ax.set_ylabel(city, fontsize=14, rotation=90, labelpad=20)
            else:
                ax.set_title(f"Año {year}", fontsize=16)
            ax.axis('off')

    # Barra de color y Título
    cbar_ax = fig.add_axes([0.15, 0.05, 0.7, 0.03])
    fig.colorbar(sm, cax=cbar_ax, orientation='horizontal', label='Ingreso Real Promedio (Pesos Constantes)')
    
    plt.suptitle(f"Ingreso Real Promedio (+65): {agglomerate_name}\n{trend_str} del {abs(change_pct):.1f}% entre {YEARS[0]} y {YEARS[1]}", 
                 fontsize=18, y=0.95)
    
    plt.subplots_adjust(bottom=0.15)
    if zoom: plt.subplots_adjust(top=0.88, bottom=0.15)
    
    print(f"   Guardando: {filename}")
    plt.savefig(filename)
    plt.close()

# Ejecución
generar_mapa(7, 'Posadas', 'mapa_posadas_65plus_real_v3.png')
generar_mapa(31, 'Ushuaia - Rio Grande', 'mapa_ushuaia_65plus_real_zoom_v3.png', zoom=True)

print(">>> ¡Proceso terminado exitosamente!")