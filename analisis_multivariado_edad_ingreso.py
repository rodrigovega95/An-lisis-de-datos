import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os

# =============================================================================
# 1. CONFIGURACIÓN
# =============================================================================
FILE_POSADAS = "eph_Posadas_7.csv"
FILE_USHUAIA = "eph_Ushuaia_RioGrande_31.csv"
FILE_INFLACION = "Inflación Y Deflación - Hoja 1.csv"

# Años a comparar
ANIOS_ANALISIS = [2017, 2024]

# =============================================================================
# 2. FUNCIONES DE CARGA Y LIMPIEZA
# =============================================================================

def cargar_inflacion(ruta):
    print(f"--- Cargando inflación desde: {ruta} ---")
    try:
        # 1. Leemos con header=3 (fila 4) donde suelen estar los datos
        try:
            df = pd.read_csv(ruta, header=3, encoding='utf-8')
        except:
            df = pd.read_csv(ruta, header=3, encoding='latin-1', sep=';')
            if len(df.columns) < 2:
                df = pd.read_csv(ruta, header=3, encoding='latin-1')

        # 2. SELECCIÓN POR POSICIÓN (Blind Selection)
        # Tomamos Trimestre (col 0), Año (col 1) e IPC (col 4)
        # Esto evita el error de "nombre de columna no encontrado"
        if len(df.columns) >= 5:
            df = df.iloc[:, [0, 1, 4]].copy()
            df.columns = ['Trimestre', 'Año', 'IPC']
        else:
            print("ERROR: El archivo no tiene suficientes columnas.")
            return pd.DataFrame()

        # 3. Limpieza de datos (Manejo de comas y puntos)
        # Convertimos todo a string primero para reemplazar ',' por '.' de forma segura
        for col in ['Trimestre', 'Año', 'IPC']:
            df[col] = df[col].astype(str).str.replace(',', '.', regex=False)
            df[col] = pd.to_numeric(df[col], errors='coerce')

        # 4. Eliminar filas vacías
        df = df.dropna()

        print(f"   -> Éxito. {len(df)} registros de inflación cargados.")
        return df

    except Exception as e:
        print(f"XXX ERROR CRÍTICO leyendo inflación: {e}")
        return pd.DataFrame()

def obtener_datos_edad_ingreso(ruta, nombre_aglomerado):

    print(f"Procesando {nombre_aglomerado}...")
    try:
        try:
            df = pd.read_csv(ruta, encoding='utf-8')
        except:
            df = pd.read_csv(ruta, encoding='latin-1')

        # 1. Filtro de Años
        df = df[df['ANO4'].isin(ANIOS_ANALISIS)].copy()
        
        # 2. Filtro de Ocupados (Estado=1) con Ingreso Ocup. Principal > 0 (P21)
        # Esto elimina automáticamente los -9 (no respuesta) y los 0.
        df = df[(df['ESTADO'] == 1) & (df['P21'] > 0)].copy()
        
        # Seleccionamos solo lo necesario para ahorrar memoria
        cols = ['ANO4', 'TRIMESTRE', 'CH06', 'P21', 'PONDIIO']
        df_final = df[cols].copy()
        df_final['Ciudad'] = nombre_aglomerado
        
        return df_final
        
    except Exception as e:
        print(f"Error procesando {ruta}: {e}")
        return pd.DataFrame()

# =============================================================================
# 3. PROCESAMIENTO PRINCIPAL
# =============================================================================

# 1. Cargar Datos
df_ipc = cargar_inflacion(FILE_INFLACION)
df_pos = obtener_datos_edad_ingreso(FILE_POSADAS, "Posadas")
df_ush = obtener_datos_edad_ingreso(FILE_USHUAIA, "Ushuaia - Río Grande")

df_total = pd.concat([df_pos, df_ush])

if not df_ipc.empty and not df_total.empty:
    
    # 2. Unir con Inflación
    print("Calculando ingresos reales...")
    df_merged = pd.merge(df_total, df_ipc, left_on=['ANO4', 'TRIMESTRE'], right_on=['Año', 'Trimestre'], how='left')
    
    # 3. Calcular Ingreso Real (Base 2016)
    df_merged['Ingreso_Real'] = df_merged['P21'] / df_merged['IPC']
    
    # 4. Crear Rangos de Edad (Binning)
    # Definimos los cortes: 18, 25, 35, 45, 55, 65, 100
    bins = [18, 25, 35, 45, 55, 65, 100]
    labels = ['18-24', '25-34', '35-44', '45-54', '55-64', '65+']
    
    df_merged['Grupo_Etario'] = pd.cut(df_merged['CH06'], bins=bins, labels=labels, right=False)
    
    # Filtramos solo mayores de 18 para el análisis laboral
    df_merged = df_merged[df_merged['CH06'] >= 18]
    
    # 5. Calcular Promedios Ponderados
    # Agrupamos por Ciudad, Año y Grupo de Edad
    resultados = []
    grouper = df_merged.groupby(['Ciudad', 'ANO4', 'Grupo_Etario'])
    
    for name, group in grouper:
        ciudad, anio, edad = name
        if group['PONDIIO'].sum() > 0:
            # Media Ponderada
            media = (group['Ingreso_Real'] * group['PONDIIO']).sum() / group['PONDIIO'].sum()
            resultados.append({
                'Ciudad': ciudad,
                'Año': anio,
                'Grupo_Etario': edad,
                'Ingreso_Real_Promedio': media
            })
            
    df_plot = pd.DataFrame(resultados)
    
    # Mostrar tabla en consola
    print("\n--- RESULTADOS (Ingreso Real Promedio) ---")
    print(df_plot)

    # =========================================================================
    # 4. GENERAR GRÁFICO MULTIVARIADO
    # =========================================================================
    print("\nGenerando gráfico comparativo...")
    sns.set_style("whitegrid")
    
    # Usamos catplot para crear sub-gráficos por ciudad
    g = sns.catplot(
        data=df_plot,
        x='Grupo_Etario',
        y='Ingreso_Real_Promedio',
        hue='Año',
        col='Ciudad',          # Un gráfico por ciudad
        kind='point',          # Gráfico de puntos y líneas
        palette={2017: 'blue', 2024: 'red'}, # Colores específicos
        height=6,
        aspect=1.2,
        markers=["o", "s"],
        linestyles=["-", "--"]
    )
    
    # Personalización
    g.set_axis_labels("Grupo Etario", "Ingreso Real Promedio (Base Q4 2016)")
    g.fig.suptitle("Evolución del Ingreso Real por Edad: 2017 vs 2024", y=1.05, fontsize=16)
    
    # Guardar
    output_file = "ingreso_por_edad_comparativo.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"¡Gráfico guardado exitosamente como: {output_file}!")
    plt.show()

else:
    print("No se pudo completar el análisis (faltan datos).")