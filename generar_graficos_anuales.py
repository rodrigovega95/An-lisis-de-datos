import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os

# =============================================================================
# 1. CONFIGURACIÓN DE ARCHIVOS
# =============================================================================
# Ajusta estos nombres exactamente a como los tengas en tu carpeta
FILE_POSADAS = "eph_Posadas_7.csv"
FILE_USHUAIA = "eph_Ushuaia_RioGrande_31.csv"

# PON AQUÍ EL NOMBRE DE TU ARCHIVO DE INFLACIÓN (sea .xlsx o .csv)
FILE_INFLACION = "Inflación Y Deflación.xlsx" 

# =============================================================================
# 2. FUNCIONES DE LECTURA ROBUSTA
# =============================================================================

def cargar_inflacion_robusto(path):
    """
    Detecta si es Excel o CSV y lo carga correctamente.
    Busca automáticamente la fila de encabezados.
    """
    ext = os.path.splitext(path)[1].lower()
    
    print(f"Cargando archivo de inflación: {path} (Tipo detectado: {ext})")
    
    try:
        if ext in ['.xls', '.xlsx']:
            # Es un Excel: Usamos read_excel
            # Asumimos header=3 (fila 4) basado en tu archivo anterior
            return pd.read_excel(path, header=3, engine='openpyxl')
            
        else:
            # Es un CSV: Probamos varias configuraciones
            # Intento 1: Separador coma, encoding utf-8
            try:
                return pd.read_csv(path, header=3, encoding='utf-8')
            except:
                pass
            
            # Intento 2: Separador punto y coma (común en español), encoding latin-1
            try:
                return pd.read_csv(path, header=3, sep=';', encoding='latin-1')
            except:
                pass
            
            # Intento 3: Leer como CSV normal con latin-1
            return pd.read_csv(path, header=3, encoding='latin-1')

    except Exception as e:
        print(f"ERROR CRÍTICO al leer {path}: {e}")
        return None

def limpiar_inflacion(df):
    """Se queda solo con las columnas necesarias."""
    if df is None: return None
    
    # Buscamos las columnas por posición para evitar errores de nombre
    # Esperamos: Col 0 (Trimestre), Col 1 (Año), Col 4 (IPC/Acumulada)
    try:
        df_clean = df.iloc[:, [0, 1, 4]].copy()
        df_clean.columns = ['Trimestre', 'Año', 'IPC']
        
        # Limpieza de tipos
        df_clean['Trimestre'] = pd.to_numeric(df_clean['Trimestre'], errors='coerce')
        df_clean['Año'] = pd.to_numeric(df_clean['Año'], errors='coerce')
        df_clean['IPC'] = pd.to_numeric(df_clean['IPC'], errors='coerce')
        
        return df_clean.dropna()
    except Exception as e:
        print(f"Error al limpiar columnas de inflación: {e}")
        return None

def calcular_tasas(df_path, nombre_aglomerado):
    print(f"Procesando {nombre_aglomerado} desde {df_path}...")
    # Leer CSV de EPH (intentando separadores comunes)
    try:
        df = pd.read_csv(df_path)
    except:
        df = pd.read_csv(df_path, sep=';', encoding='latin-1')

    df = df[df['ESTADO'] != 0].copy()
    
    resultados = []
    grouped = df.groupby(['ANO4', 'TRIMESTRE'])
    
    for (anio, trim), grupo in grouped:
        pond_pob = grupo['PONDERA']
        pob_total = pond_pob.sum()
        pea = grupo[grupo['ESTADO'].isin([1, 2])]['PONDERA'].sum()
        ocupados = grupo[grupo['ESTADO'] == 1]['PONDERA'].sum()
        desocupados = grupo[grupo['ESTADO'] == 2]['PONDERA'].sum()
        
        tasa_act = pea / pob_total if pob_total > 0 else 0
        tasa_emp = ocupados / pob_total if pob_total > 0 else 0
        tasa_des = desocupados / pea if pea > 0 else 0
        
        # Ingreso
        grupo_ing = grupo[grupo['P47T'] >= 0]
        if not grupo_ing.empty:
            media_ing = (grupo_ing['P47T'] * grupo_ing['PONDII']).sum() / grupo_ing['PONDII'].sum()
        else:
            media_ing = 0
            
        resultados.append({
            'Aglomerado': nombre_aglomerado, 'Año': anio, 'Trimestre': trim,
            'Tasa Actividad': tasa_act, 'Tasa Empleo': tasa_emp, 
            'Tasa Desocupación': tasa_des, 'Ingreso Nominal': media_ing
        })
        
    return pd.DataFrame(resultados)

# =============================================================================
# 3. EJECUCIÓN
# =============================================================================

if __name__ == "__main__":
    try:
        # 1. Cargar Inflación
        raw_ipc = cargar_inflacion_robusto(FILE_INFLACION)
        if raw_ipc is None: raise Exception("No se pudo cargar el archivo de inflación.")
        
        df_ipc = limpiar_inflacion(raw_ipc)
        print("Inflación procesada correctamente.")
        
        # 2. Calcular Tasas
        df_pos = calcular_tasas(FILE_POSADAS, "Posadas")
        df_ush = calcular_tasas(FILE_USHUAIA, "Ushuaia-Río Grande")
        
        # 3. Unir y Calcular Real
        df_full = pd.concat([df_pos, df_ush])
        df_merged = pd.merge(df_full, df_ipc, on=['Año', 'Trimestre'], how='left')
        df_merged['Ingreso Real'] = df_merged['Ingreso Nominal'] / df_merged['IPC']
        
        # 4. Anualizar
        df_anual = df_merged.groupby(['Aglomerado', 'Año'])[[
            'Tasa Actividad', 'Tasa Empleo', 'Tasa Desocupación', 'Ingreso Real'
        ]].mean().reset_index()
        
        print("\nGenerando gráficos...")
        
        # 5. Graficar
        sns.set_style("whitegrid")
        
        def plot(col, title, fname, is_pct=True):
            plt.figure(figsize=(10,6))
            sns.lineplot(data=df_anual, x='Año', y=col, hue='Aglomerado', style='Aglomerado', 
                         markers=True, dashes=False, linewidth=2.5, palette="tab10")
            plt.title(title, fontsize=14)
            if is_pct:
                plt.gca().yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: '{:.0%}'.format(x)))
                plt.ylabel("Tasa")
            else:
                plt.ylabel("Pesos Constantes")
            plt.tight_layout()
            plt.savefig(fname, dpi=300)
            print(f"Guardado: {fname}")
            plt.close()

        plot('Tasa Desocupación', 'Evolución Anual: Desocupación', 'anual_desocupacion.png')
        plot('Tasa Empleo', 'Evolución Anual: Empleo', 'anual_empleo.png')
        plot('Tasa Actividad', 'Evolución Anual: Actividad', 'anual_actividad.png')
        plot('Ingreso Real', 'Evolución Anual: Ingreso Real', 'anual_ingreso.png', is_pct=False)
        
        print("\n¡Listo! Revisa las imágenes generadas en tu carpeta.")

    except Exception as e:
        print(f"\n--- ERROR ---: {e}")