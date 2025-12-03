import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# =============================================================================
# 1. CONFIGURACIÓN Y CARGA
# =============================================================================
FILE_POSADAS = "eph_Posadas_7.csv"
FILE_USHUAIA = "eph_Ushuaia_RioGrande_31.csv"

try:
    # Carga robusta (intenta coma, si falla intenta punto y coma)
    try:
        df_pos = pd.read_csv(FILE_POSADAS)
        df_ush = pd.read_csv(FILE_USHUAIA)
    except:
        df_pos = pd.read_csv(FILE_POSADAS, sep=';', encoding='latin-1')
        df_ush = pd.read_csv(FILE_USHUAIA, sep=';', encoding='latin-1')
except Exception as e:
    print(f"Error crítico cargando archivos: {e}")
    exit()

# Unir y preparar
df_all = pd.concat([df_pos, df_ush])
df_all['Aglomerado_Nombre'] = df_all['AGLOMERADO'].map({7: 'Posadas', 31: 'Ushuaia - Río Grande'})
df_all = df_all[df_all['ESTADO'] != 0]

# =============================================================================
# 2. CÁLCULO DE TASAS (SIN FUTUREWARNING)
# =============================================================================
# Creamos columnas ponderadas primero para evitar usar .apply() complejo
df_all['w_Poblacion'] = df_all['PONDERA']
df_all['w_PEA'] = df_all['PONDERA'] * df_all['ESTADO'].isin([1, 2])
df_all['w_Ocupados'] = df_all['PONDERA'] * (df_all['ESTADO'] == 1)
df_all['w_Desocupados'] = df_all['PONDERA'] * (df_all['ESTADO'] == 2)

# Agrupamos y sumamos (esto es rápido y no da error)
grouped = df_all.groupby(['Aglomerado_Nombre', 'ANO4'])[[
    'w_Poblacion', 'w_PEA', 'w_Ocupados', 'w_Desocupados'
]].sum().reset_index()

# Calculamos las tasas finales
grouped['Tasa Actividad'] = grouped['w_PEA'] / grouped['w_Poblacion']
grouped['Tasa Empleo'] = grouped['w_Ocupados'] / grouped['w_Poblacion']
grouped['Tasa Desocupación'] = grouped['w_Desocupados'] / grouped['w_PEA']

# =============================================================================
# 3. GRAFICAR (FORMATO ORIGINAL: 2 PANELES, 3 CURVAS CADA UNO)
# =============================================================================
sns.set_theme(style="whitegrid")

# Crear figura con 2 subplots (Posadas a la izq, Ushuaia a la der)
fig, axes = plt.subplots(1, 2, figsize=(16, 6), sharey=True)

aglomerados = ['Posadas', 'Ushuaia - Río Grande']
metricas = ['Tasa Actividad', 'Tasa Empleo', 'Tasa Desocupación']
colores = ['blue', 'green', 'red']     # Azul para Actividad, Verde para Empleo, Rojo para Desocupación
marcadores = ['o', 's', '^']           # Círculo, Cuadrado, Triángulo

for ax, aglo in zip(axes, aglomerados):
    # Filtrar datos solo para este aglomerado
    data_aglo = grouped[grouped['Aglomerado_Nombre'] == aglo]
    
    # Graficar cada métrica
    for metric, color, marker in zip(metricas, colores, marcadores):
        sns.lineplot(
            data=data_aglo,
            x='ANO4',
            y=metric,
            marker=marker,
            color=color,
            label=metric,
            linewidth=2.5,
            ax=ax
        )
    
    # Formato del subplot
    ax.set_title(aglo, fontsize=16, fontweight='bold')
    ax.set_xlabel('Año')
    ax.set_ylabel('Porcentaje')
    
    # Eje Y en porcentaje (0.45 -> 45%)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: '{:.0%}'.format(x)))
    
    # Etiquetas de valor (Solo para Desocupación para no saturar, o quita el if para todas)
    for x, y in zip(data_aglo['ANO4'], data_aglo['Tasa Desocupación']):
        ax.annotate(f'{y:.1%}', (x, y), 
                    textcoords="offset points", xytext=(0,10), 
                    ha='center', color='red', fontsize=9, fontweight='bold')
    
    ax.legend(loc='best')
    ax.grid(True, linestyle='--', alpha=0.6)

plt.suptitle('Evolución de Tasas Laborales (2017-2025)', fontsize=18)
plt.tight_layout()

# Guardar
nombre_salida = 'tasas_laborales_por_ciudad.png'
plt.savefig(nombre_salida, dpi=300)
print(f"¡Listo! Gráfico guardado como: {nombre_salida}")
plt.show()