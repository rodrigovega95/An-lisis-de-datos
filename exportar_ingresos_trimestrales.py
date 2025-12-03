import pandas as pd

def exportar_ingresos_trimestrales_excel(lista_archivos, nombre_salida="Analisis_Ingresos_Trimestrales.xlsx"):
    """
    Calcula el ingreso individual promedio por TRIMESTRE y cuenta los casos de no respuesta (-9).
    Guarda los resultados en un archivo Excel.
    """
    resultados_totales = []

    print(">>> INICIANDO PROCESO DE EXPORTACIÓN TRIMESTRAL A EXCEL <<<\n")

    for item in lista_archivos:
        ruta = item["ruta"]
        nombre_ciudad = item["nombre"]
        
        try:
            print(f"--- Procesando archivo: {nombre_ciudad} ---")
            
            # Intentamos leer con diferentes encodings por seguridad
            try:
                df = pd.read_csv(ruta, encoding='utf-8')
            except:
                df = pd.read_csv(ruta, encoding='latin-1')

            # ==================================================================
            # AGRUPACIÓN: AÑO Y TRIMESTRE
            # ==================================================================
            # Aquí está el cambio principal: agregamos 'TRIMESTRE' al groupby
            for (anio, trim), datos_trim in df.groupby(['ANO4', 'TRIMESTRE']):
                
                # 1. CONTAR LOS -9 (NO RESPUESTA)
                casos_no_respuesta = len(datos_trim[datos_trim['P47T'] == -9])
                
                # Mensaje opcional por consola (para no saturar, podemos comentar el print)
                # print(f"   [{anio}-T{trim}] -9 encontrados: {casos_no_respuesta}")

                # 2. CALCULAR EL PROMEDIO PONDERADO
                # Filtramos para quedarnos solo con ingresos válidos (>= 0)
                df_validos = datos_trim[datos_trim['P47T'] >= 0].copy()

                if not df_validos.empty and df_validos['PONDII'].sum() > 0:
                    # Fórmula: Suma(Ingreso * Ponderador) / Suma(Ponderadores)
                    ingreso_total_pond = (df_validos['P47T'] * df_validos['PONDII']).sum()
                    poblacion_pond = df_validos['PONDII'].sum()
                    
                    promedio = ingreso_total_pond / poblacion_pond
                else:
                    promedio = 0

                # Guardamos la fila de datos con el nuevo campo Trimestre
                resultados_totales.append({
                    "Aglomerado": nombre_ciudad,
                    "Año": anio,
                    "Trimestre": trim,  # <--- Columna Nueva
                    "Ingreso Individual Promedio": promedio,
                    "Casos No Respuesta (-9)": casos_no_respuesta,
                    "Casos Válidos Usados": len(df_validos)
                })
                
            print(f"   -> Procesamiento completado para {nombre_ciudad}.\n")

        except Exception as e:
            print(f"Error crítico leyendo {ruta}: {e}")

    # ==========================================================================
    # CREACIÓN DEL EXCEL
    # ==========================================================================
    if resultados_totales:
        df_final = pd.DataFrame(resultados_totales)
        
        # Ordenamos por Aglomerado, Año y Trimestre
        df_final = df_final.sort_values(by=["Aglomerado", "Año", "Trimestre"])
        
        # Guardar en Excel
        df_final.to_excel(nombre_salida, index=False, sheet_name="Resumen Trimestral")
        
        print("="*60)
        print(f"¡ÉXITO! Archivo guardado como: {nombre_salida}")
        print("="*60)
        print("\nMuestra de los datos:")
        print(df_final.head())
    else:
        print("No se generaron datos para guardar.")

# ==============================================================================
# EJECUCIÓN DE LA FUNCIÓN
# ==============================================================================

mis_archivos = [
    {"ruta": "eph_Posadas_7.csv", "nombre": "Posadas"},
    {"ruta": "eph_Ushuaia_RioGrande_31.csv", "nombre": "Ushuaia - Río Grande"}
]

# Llamamos a la función
exportar_ingresos_trimestrales_excel(mis_archivos, "Analisis_Ingresos_Trimestrales.xlsx")