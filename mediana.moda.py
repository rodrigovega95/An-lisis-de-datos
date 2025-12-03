import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# =============================================================================
# 1. CARGA DE DATOS
# =============================================================================
FILE_POSADAS = "eph_Posadas_7.csv"
FILE_USHUAIA = "eph_Ushuaia_RioGrande_31.csv"

try:
    df_pos = pd.read_csv(FILE_POSADAS)
    df_ush = pd.read_csv(FILE_USHUAIA)
except:
    df_pos = pd.read_csv(FILE_POSADAS, sep=';', encoding='latin-1')
    df_ush = pd.read_csv(FILE_USHUAIA, sep=';', encoding='latin-1')

df_all = pd.concat([df_pos, df_ush])
df_all['Aglomerado_Nombre'] = df_all['AGLOMERADO'].map({7: 'Posadas', 31: 'Ushuaia - Río Grande'})
df_all = df_all[df_all['ESTADO'] != 0]

# =============================================================================
# 2. CÁLCULO: TASAS LABORALES (PROMEDIO VS MEDIANA)
# =============================================================================

# A) Tasas Trimestrales (para sacar la mediana después)
q_grouped = df_all.groupby(['Aglomerado_Nombre', 'ANO4', 'TRIMESTRE']).apply(
    lambda x: pd.Series({
        'PEA': x.loc[x['ESTADO'].isin([1, 2]), 'PONDERA'].sum(),
        'Ocupados': x.loc[x['ESTADO'] == 1, 'PONDERA'].sum(),
        'Desocupados': x.loc[x['ESTADO'] == 2, 'PONDERA'].sum(),
        'Poblacion': x['PONDERA'].sum()
    })
).reset_index()

# Calcular tasas por trimestre
q_grouped['Tasa Actividad'] = q_grouped['PEA'] / q_grouped['Poblacion']
q_grouped['Tasa Empleo'] = q_grouped['Ocupados'] / q_grouped['Poblacion']
q_grouped['Tasa Desocupación'] = q_grouped['Desocupados'] / q_grouped['PEA']

# B) Agrupar por AÑO para obtener la MEDIANA de los 4 trimestres
df_mediana = q_grouped.groupby(['Aglomerado_Nombre', 'ANO4'])[[
    'Tasa Actividad', 'Tasa Empleo', 'Tasa Desocupación'
]].median().reset_index()

# C) Agrupar por AÑO para obtener el "PROMEDIO" (Suma anual ponderada, tu gráfico original)
# Nota: Matemáticamente es la tasa anual consolidada
df_anual = df_all.groupby(['Aglomerado_Nombre', 'ANO4']).apply(
    lambda x: pd.Series({
        'Pop': x['PONDERA'].sum(),
        'PEA': x.loc[x['ESTADO'].isin([1, 2]), 'PONDERA'].sum(),
        'Ocu': x.loc[x['ESTADO'] == 1, 'PONDERA'].sum(),
        'Des': x.loc[x['ESTADO'] == 2, 'PONDERA'].sum()
    })
).reset_index()

df_promedio = df_anual.copy()
df_promedio['Tasa Actividad'] = df_promedio['PEA'] / df_promedio['Pop']
df_promedio['Tasa Empleo'] = df_promedio['Ocu'] / df_promedio['Pop']
df_promedio['Tasa Desocupación'] = df_promedio['Des'] / df_promedio['PEA']

# =============================================================================
# 3. CÁLCULO: INGRESOS (MEDIA VS MEDIANA)
# =============================================================================
df_ing = df_all[df_all['P47T'] > 0].copy() # Solo ingresos positivos

def weighted_median(data, val, weight):
    d = data.sort_values(val)
    cumsum = d[weight].cumsum()
    cutoff = d[weight].sum() / 2.0
    return d[cumsum >= cutoff][val].iloc[0]

def weighted_mean(data, val, weight):
    return (data[val] * data[weight]).sum() / data[weight].sum()

df_ingresos = df_ing.groupby(['Aglomerado_Nombre', 'ANO4']).apply(
    lambda x: pd.Series({
        'Media': weighted_mean(x, 'P47T', 'PONDII'),
        'Mediana': weighted_median(x, 'P47T', 'PONDII')
    })
).reset_index()

# =============================================================================
# 4. GRAFICAR
# =============================================================================
sns.set_theme(style="whitegrid")

# --- GRÁFICO 1: TASAS (Promedio vs Mediana) ---
fig1, axes1 = plt.subplots(1, 2, figsize=(16, 6), sharey=True)
metricas = ['Tasa Actividad', 'Tasa Empleo', 'Tasa Desocupación']
colores = {'Tasa Actividad': 'blue', 'Tasa Empleo': 'green', 'Tasa Desocupación': 'red'}

for ax, aglo in zip(axes1, ['Posadas', 'Ushuaia - Río Grande']):
    # Datos del aglomerado
    d_prom = df_promedio[df_promedio['Aglomerado_Nombre'] == aglo]
    d_med = df_mediana[df_mediana['Aglomerado_Nombre'] == aglo]
    
    for metrica in metricas:
        c = colores[metrica]
        # Línea Sólida: Promedio (Anual)
        sns.lineplot(data=d_prom, x='ANO4', y=metrica, color=c, marker='o', ax=ax, label=f'{metrica} (Anual)')
        # Línea Punteada: Mediana (Trimestral)
        sns.lineplot(data=d_med, x='ANO4', y=metrica, color=c, marker='x', linestyle='--', ax=ax, label=f'{metrica} (Mediana Q)')
    
    ax.set_title(f"{aglo}: Promedio vs Mediana", fontsize=14)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: '{:.0%}'.format(x)))
    ax.set_xlabel('Año')
    ax.set_ylabel('Tasa')
    ax.legend(fontsize=8)

plt.suptitle('Tasas Laborales: Comparación Valor Anual vs Mediana Trimestral', fontsize=16)
plt.tight_layout()
plt.savefig('tasas_promedio_vs_mediana.png')
print("Generado: tasas_promedio_vs_mediana.png")

# --- GRÁFICO 2: INGRESOS (Media vs Mediana) ---
fig2, axes2 = plt.subplots(1, 2, figsize=(16, 6))

for ax, aglo in zip(axes2, ['Posadas', 'Ushuaia - Río Grande']):
    d_ing = df_ingresos[df_ingresos['Aglomerado_Nombre'] == aglo]
    
    sns.lineplot(data=d_ing, x='ANO4', y='Media', color='purple', marker='o', label='Ingreso Promedio', ax=ax)
    sns.lineplot(data=d_ing, x='ANO4', y='Mediana', color='orange', marker='s', linestyle='--', label='Ingreso Mediana', ax=ax)
    
    ax.set_title(f"Ingresos en {aglo}", fontsize=14)
    ax.set_xlabel('Año')
    ax.set_ylabel('Pesos ($)')
    ax.grid(True, which='both', linestyle='--', alpha=0.5)

plt.suptitle('Evolución de Ingresos Individuales: Promedio vs Mediana', fontsize=16)
plt.tight_layout()
plt.savefig('ingresos_media_mediana.png')
print("Generado: ingresos_media_mediana.png")

plt.show()