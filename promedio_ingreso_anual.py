# import pandas as pd

# # Archivos a procesar (Asegúrate de que estén en la misma carpeta)
# ARCHIVOS = [
#     {"ruta": "eph_Posadas_7.csv", "nombre": "Posadas"},
#     {"ruta": "eph_Ushuaia_RioGrande_31.csv", "nombre": "Ushuaia-Río Grande"}
# ]

# RESULTADOS = []

# print("--- INICIO DEL PROCESAMIENTO ---\n")

# for item in ARCHIVOS:
#     archivo = item["ruta"]
#     ciudad = item["nombre"]
    
#     try:
#         print(f"Procesando: {ciudad} ({archivo})...")
#         df = pd.read_csv(archivo)
        
#         # ==============================================================================
#         # FILTRO DE VALORES -9 (COMENTADO)
#         # ==============================================================================
#         # Si descomentas la siguiente línea, se borrarán todos los registros con -9
#         # antes de contar o calcular nada.
#         # df = df[df['P47T'] != -9].copy()
        
#         # Agrupamos por año
#         grupos = df.groupby('ANO4')
        
#         for anio, datos_anio in grupos:
            
#             # 1. CONTAR LOS -9 (NO RESPUESTA)
#             # Filtramos cuántos registros tienen P47T igual a -9
#             cantidad_no_respuesta = len(datos_anio[datos_anio['P47T'] == -9])
            
#             # Mensaje por consola solicitado
#             print(f"   [{ciudad} - {anio}] Casos con ingreso -9 (No respuesta): {cantidad_no_respuesta}")
            
#             # 2. CALCULAR PROMEDIO PONDERADO DE INGRESOS
#             # Para el promedio matemático, SIEMPRE debemos usar solo los ingresos válidos (>= 0).
#             # Si metemos los -9 en la fórmula matemática, el promedio daría error o negativo.
            
#             datos_validos = datos_anio[datos_anio['P47T'] >= 0].copy()
            
#             if not datos_validos.empty:
#                 # Fórmula: Suma(Ingreso * Ponderador) / Suma(Ponderador)
#                 # Usamos PONDII que es el ponderador específico para ingresos individuales
#                 ingreso_ponderado = (datos_validos['P47T'] * datos_validos['PONDII']).sum()
#                 poblacion_ponderada = datos_validos['PONDII'].sum()
                
#                 promedio = ingreso_ponderado / poblacion_ponderada if poblacion_ponderada > 0 else 0
#             else:
#                 promedio = 0
            
#             # Guardamos el resultado
#             RESULTADOS.append({
#                 'Aglomerado': ciudad,
#                 'Año': anio,
#                 'Ingreso_Promedio_Individual': round(promedio, 2),
#                 'Casos_No_Respuesta': cantidad_no_respuesta
#             })
            
#         print("-" * 50)

#     except Exception as e:
#         print(f"Error procesando {archivo}: {e}")

# # ==============================================================================
# # MOSTRAR TABLA FINAL
# # ==============================================================================
# print("\n--- RESUMEN DE INGRESOS ANUALES ---")
# df_resumen = pd.DataFrame(RESULTADOS)

# # Ordenamos para mejor visualización
# df_resumen = df_resumen.sort_values(by=['Aglomerado', 'Año'])

# print(df_resumen)

# # Opcional: Guardar en CSV
# # df_resumen.to_csv("resumen_ingresos_con_reporte_negativos.csv", index=False)

import pandas as pd

def exportar_ingresos_anuales_excel(lista_archivos, nombre_salida="reporte_ingresos_anuales.xlsx"):
    """
    Calcula el ingreso individual promedio anual y cuenta los casos de no respuesta (-9).
    Guarda los resultados en un archivo Excel.
    """
    resultados_totales = []

    print(">>> INICIANDO PROCESO DE EXPORTACIÓN A EXCEL <<<\n")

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
            # FILTRO OPCIONAL DE VALORES -9 (COMENTADO)
            # ==================================================================
            # Si descomentas la siguiente línea, se eliminarán los registros con -9
            # ANTES de hacer cualquier conteo. (No recomendado si quieres contar los errores)
            # df = df[df['P47T'] != -9].copy()
            # ==================================================================

            # Agrupamos por año
            for anio, datos_anio in df.groupby('ANO4'):
                
                # 1. CONTAR LOS -9 (NO RESPUESTA)
                # Estos son los casos donde la persona no contestó su ingreso
                casos_no_respuesta = len(datos_anio[datos_anio['P47T'] == -9])
                
                # Mensaje en consola solicitado
                print(f"   [{anio}] Se encontraron {casos_no_respuesta} casos con valor -9.")

                # 2. CALCULAR EL PROMEDIO PONDERADO
                # Filtramos para quedarnos solo con ingresos válidos (>= 0)
                # Matemáticamente no podemos promediar un -9 con un sueldo real.
                df_validos = datos_anio[datos_anio['P47T'] >= 0].copy()

                if not df_validos.empty and df_validos['PONDII'].sum() > 0:
                    # Fórmula: Suma(Ingreso * Ponderador) / Suma(Ponderadores)
                    ingreso_total_pond = (df_validos['P47T'] * df_validos['PONDII']).sum()
                    poblacion_pond = df_validos['PONDII'].sum()
                    
                    promedio = ingreso_total_pond / poblacion_pond
                else:
                    promedio = 0

                # Guardamos la fila de datos
                resultados_totales.append({
                    "Aglomerado": nombre_ciudad,
                    "Año": anio,
                    "Ingreso Individual Promedio": promedio,
                    "Casos No Respuesta (-9)": casos_no_respuesta,
                    "Casos Válidos Usados": len(df_validos)
                })
                
            print("   -> Año completado.\n")

        except Exception as e:
            print(f"Error crítico leyendo {ruta}: {e}")

    # ==========================================================================
    # CREACIÓN DEL EXCEL
    # ==========================================================================
    if resultados_totales:
        df_final = pd.DataFrame(resultados_totales)
        
        # Ordenamos para que quede prolijo
        df_final = df_final.sort_values(by=["Aglomerado", "Año"])
        
        # Guardar en Excel
        df_final.to_excel(nombre_salida, index=False, sheet_name="Resumen Ingresos")
        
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

# Definimos tus archivos
mis_archivos = [
    {"ruta": "eph_Posadas_7.csv", "nombre": "Posadas"},
    {"ruta": "eph_Ushuaia_RioGrande_31.csv", "nombre": "Ushuaia - Río Grande"}
]

# Llamamos a la función
exportar_ingresos_anuales_excel(mis_archivos, "Analisis_Ingresos_Anuales.xlsx")