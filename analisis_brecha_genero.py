import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# =============================================================================
# 1. CONFIGURACIÓN DE ARCHIVOS
# =============================================================================
FILE_POSADAS = "eph_Posadas_7.csv"
FILE_USHUAIA = "eph_Ushuaia_RioGrande_31.csv"
FILE_INFLACION = "Inflación Y Deflación - Hoja 1.csv"

# =============================================================================
# 2. FUNCIONES DE CARGA Y LIMPIEZA
# =============================================================================

def cargar_inflacion(ruta):
    print(f"--- Cargando inflación: {ruta} ---")
    try:
        # Intentamos leer con header=3 (fila 4)
        try:
            df = pd.read_csv(ruta, header=3, encoding='utf-8')
        except:
            df = pd.read_csv(ruta, header=3, encoding='latin-1')

        # Selección robusta de columnas (Trimestre, Año, IPC)
        if len(df.columns) >= 5:
            df = df.iloc[:, [0, 1, 4]].copy()
            df.columns = ['Trimestre', 'Año', 'IPC']
            
            # Limpieza numérica
            for col in df.columns:
                # Reemplazamos comas por puntos por si acaso
                if df[col].dtype == object:
                    df[col] = df[col].astype(str).str.replace(',', '.', regex=False)
                df[col] = pd.to_numeric(df[col], errors='coerce')
            
            return df.dropna()
        else:
            print("ERROR: Estructura de inflación incorrecta.")
            return pd.DataFrame()
    except Exception as e:
        print(f"Error leyendo inflación: {e}")
        return pd.DataFrame()

def obtener_datos_genero(ruta, nombre_ciudad):
    print(f"Procesando {nombre_ciudad}...")
    try:
        try:
            df = pd.read_csv(ruta, encoding='utf-8')
        except:
            df = pd.read_csv(ruta, encoding='latin-1')

        # Filtros: Años 2017 y 2024, Ocupados (1), Ingreso > 0
        df = df[df['ANO4'].isin([2017, 2024])].copy()
        df = df[(df['ESTADO'] == 1) & (df['P21'] > 0)].copy()
        
        # [cite_start]Mapeo de Género (Según diseño EPH: 1=Varón, 2=Mujer) [cite: 138]
        mapa_sexo = {1: 'Varón', 2: 'Mujer'}
        df['Genero'] = df['CH04'].map(mapa_sexo)
        
        df['Ciudad'] = nombre_ciudad
        
        return df[['ANO4', 'TRIMESTRE', 'Genero', 'P21', 'PONDIIO', 'Ciudad']]

    except Exception as e:
        print(f"Error procesando EPH: {e}")
        return pd.DataFrame()

# =============================================================================
# 3. CÁLCULO Y GRÁFICO
# =============================================================================

df_ipc = cargar_inflacion(FILE_INFLACION)
df_pos = obtener_datos_genero(FILE_POSADAS, "Posadas")
df_ush = obtener_datos_genero(FILE_USHUAIA, "Ushuaia - Río Grande")

df_total = pd.concat([df_pos, df_ush])

if not df_ipc.empty and not df_total.empty:
    
    # 1. Calcular Salario Real
    df_merged = pd.merge(df_total, df_ipc, left_on=['ANO4', 'TRIMESTRE'], right_on=['Año', 'Trimestre'], how='left')
    df_merged['Salario_Real'] = df_merged['P21'] / df_merged['IPC']
    
    # 2. Calcular Promedios Ponderados
    resultados = []
    grouper = df_merged.groupby(['Ciudad', 'ANO4', 'Genero'])
    
    for name, group in grouper:
        ciudad, anio, genero = name
        if group['PONDIIO'].sum() > 0:
            media = (group['Salario_Real'] * group['PONDIIO']).sum() / group['PONDIIO'].sum()
            resultados.append({
                'Ciudad': ciudad,
                'Año': anio,
                'Genero': genero,
                'Salario_Real_Promedio': media
            })
            
    df_plot = pd.DataFrame(resultados)
    
    # Ordenamos para visualización consistente
    df_plot = df_plot.sort_values(['Ciudad', 'Año', 'Genero'])

    print("\n--- RESULTADOS (Salario Real Promedio) ---")
    print(df_plot)
    
    # Calcular brecha porcentual para mostrar en consola
    print("\n--- BRECHA DE GÉNERO (Mujer vs Varón) ---")
    for (ciudad, anio), grupo in df_plot.groupby(['Ciudad', 'Año']):
        try:
            sal_v = grupo[grupo['Genero'] == 'Varón']['Salario_Real_Promedio'].values[0]
            sal_m = grupo[grupo['Genero'] == 'Mujer']['Salario_Real_Promedio'].values[0]
            brecha = ((sal_m - sal_v) / sal_v) * 100
            print(f"{ciudad} ({anio}): Mujeres ganan un {brecha:.1f}% respecto a los varones.")
        except:
            pass

    # 3. Graficar
    sns.set_style("whitegrid")
    
    # Gráfico de barras agrupadas
    g = sns.catplot(
        data=df_plot,
        x='Genero',
        y='Salario_Real_Promedio',
        hue='Año',
        col='Ciudad',
        kind='bar',
        palette={2017: 'navy', 2024: 'darkorange'},
        height=6,
        aspect=1.0
    )
    
    g.set_axis_labels("", "Salario Real (Base Q4 2016)")
    g.fig.suptitle("Brecha Salarial de Género: 2017 vs 2024", y=1.05, fontsize=16)
    
    output_file = "analisis_brecha_genero.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"\n¡Gráfico guardado como: {output_file}!")
    plt.show()

else:
    print("\nNo se pudo completar el análisis (faltan datos).")