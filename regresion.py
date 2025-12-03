import pandas as pd
import numpy as np

import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

import statsmodels.api as sm

# -----------------------------
# 1) Cargar bases
# -----------------------------
ing_tab = pd.read_csv("Ingreso-Real-Acomodado-CSV.csv", encoding="latin-1")
df = pd.read_csv("eph_consolidada_07_31_full.csv", low_memory=False)

ing_tab = ing_tab.rename(columns={
    "Trimestre": "TRIMESTRE",
    "Año": "ANO4",
    "Inflación Acumulada": "INFL_ACUM",
    "Aglomerado": "AGLOMERADO"
})

ing_tab = ing_tab[["ANO4", "TRIMESTRE", "AGLOMERADO", "INFL_ACUM"]].copy()

# Nos quedamos solo con Posadas (7) y Ushuaia-Río Grande (31)
df = df[df["AGLOMERADO"].isin([7, 31])].copy()

# Asegurar numéricos
df["ANO4"] = pd.to_numeric(df["ANO4"], errors="coerce")
df["TRIMESTRE"] = pd.to_numeric(df["TRIMESTRE"], errors="coerce")
df["AGLOMERADO"] = pd.to_numeric(df["AGLOMERADO"], errors="coerce")

# Merge inflación acumulada
df = df.merge(ing_tab, on=["ANO4", "TRIMESTRE", "AGLOMERADO"], how="left")

# Convertir ingreso
df["P21"] = pd.to_numeric(df["P21"], errors="coerce")
df["P21_valido"] = df["P21"].where(df["P21"] > 0, np.nan)

# Ingreso real
df["P21_real"] = df["P21_valido"] / df["INFL_ACUM"]

target_col = "P21_real"

# Variables del modelo
cols_modelo = [target_col, "CH04", "CH06", "ESTADO", "CH12", "AGLOMERADO"]
df_model = df[cols_modelo].copy()

# Convertir a numérico
for col in ["CH04", "CH06", "ESTADO", "CH12", "AGLOMERADO"]:
    df_model[col] = pd.to_numeric(df_model[col], errors="coerce")

# Casos observados / faltantes
mask_obs = df_model[target_col].notna()
mask_miss = df_model[target_col].isna()

df_obs = df_model[mask_obs].copy()
df_miss = df_model[mask_miss].copy()

print("Observados:", df_obs.shape, "   Faltantes:", df_miss.shape)

# Variables categóricas y numéricas
cat_vars = ["CH04", "ESTADO", "CH12", "AGLOMERADO"]
num_vars = ["CH06"]

X_obs = pd.get_dummies(df_obs[cat_vars + num_vars], drop_first=True)
y_obs = df_obs[target_col]

X_miss = pd.get_dummies(df_miss[cat_vars + num_vars], drop_first=True)
X_miss = X_miss.reindex(columns=X_obs.columns, fill_value=0)

# Train-test
X_train, X_test, y_train, y_test = train_test_split(
    X_obs, y_obs, test_size=0.2, random_state=123
)

X_train_sm = sm.add_constant(X_train)
X_test_sm  = sm.add_constant(X_test)

# -----------------------------
# REGRESIÓN LINEAL
# -----------------------------
model_lin = sm.OLS(y_train, X_train_sm).fit()
print(model_lin.summary())

y_pred_test_lin = model_lin.predict(X_test_sm)

mse_lin = mean_squared_error(y_test, y_pred_test_lin)
mae_lin = mean_absolute_error(y_test, y_pred_test_lin)
r2_lin  = r2_score(y_test, y_pred_test_lin)

print("MSE:", mse_lin)
print("MAE:", mae_lin)
print("R²:", r2_lin)

# -----------------------------
# GRAFICO RESIDUOS vs AJUSTADOS
# -----------------------------
y_fitted = model_lin.fittedvalues
resid = model_lin.resid

plt.figure(figsize=(8,4))
sns.scatterplot(x=y_fitted, y=resid, s=10)
plt.axhline(0, color="red", linestyle="--")
plt.xlabel("Valores ajustados (ŷ)")
plt.ylabel("Residuos (e)")
plt.title("Residuos vs Valores ajustados - Modelo lineal")
plt.show()

# -----------------------------
# QQ PLOT
# -----------------------------
sm.qqplot(resid, line="45", fit=True)
plt.xlim(-5, 5)
plt.ylim(-5, 80)
plt.title("QQ Plot de residuos - Modelo lineal")
plt.show()

# -----------------------------
# IMPUTACIÓN LINEAL
# -----------------------------
X_all = sm.add_constant(X_obs, has_constant='add')
cols_modelo_lin = X_all.columns

model_full = sm.OLS(y_obs, X_all).fit()

X_miss_sm = sm.add_constant(X_miss, has_constant='add')
X_miss_sm = X_miss_sm.reindex(columns=cols_modelo_lin, fill_value=0)

y_imp_lin = model_full.predict(X_miss_sm)

df["P21_real_imp_lin"] = df[target_col]
df.loc[mask_miss, "P21_real_imp_lin"] = y_imp_lin

# -----------------------------
# GRAFICO REALES VS IMPUTADOS
# -----------------------------
df["tipo_dato_lin"] = np.where(df[target_col].notna(), "Real", "Imputado_lin")

prom_lin = df.groupby(["CH12", "tipo_dato_lin"])["P21_real_imp_lin"].mean().reset_index()

plt.figure(figsize=(8,4))
sns.lineplot(
    data=prom_lin,
    x="CH12",
    y="P21_real_imp_lin",
    hue="tipo_dato_lin",
    marker="o"
)
plt.xlabel("Nivel educativo (CH12)")
plt.ylabel("Ingreso real promedio")
plt.title("Ingreso real por nivel educativo\nReales vs Imputados (modelo lineal)")
plt.xlim(0, 5)
plt.show()
  