"""Entrenamiento, comparación, evaluación y guardado del clasificador de intenciones.

Uso:  python -m ml.entrenar
Genera: models/modelo_intenciones.joblib, models/metricas_modelo.json y figuras en docs/figuras_ml/.

Diseño para evitar resultados engañosos:
  * Los mensajes se generan desde plantillas; la división entrenamiento/prueba y la validación cruzada
    se hacen POR PLANTILLA (grupos), de modo que ninguna plantilla aparece en ambos lados.
  * Además se evalúa con un conjunto de prueba INDEPENDIENTE, escrito aparte y nunca usado para entrenar.
"""
from __future__ import annotations

import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix, f1_score,
                             precision_score, recall_score)
from sklearn.model_selection import GridSearchCV, GroupShuffleSplit, StratifiedGroupKFold, cross_validate
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from config import settings
from database.catalogo_inicial import REGLAS_INTENCION
from modules.asistente import intenciones

SEMILLA = 42
DIR_FIG = settings.BASE_DIR / "docs" / "figuras_ml"


def _features(char_rango=(2, 5)):
    return FeatureUnion([
        ("palabras", TfidfVectorizer(strip_accents="unicode", lowercase=True, ngram_range=(1, 2), sublinear_tf=True)),
        ("caracteres", TfidfVectorizer(strip_accents="unicode", lowercase=True, analyzer="char_wb",
                                       ngram_range=char_rango, sublinear_tf=True)),
    ])


def _pipeline(clasificador):
    return Pipeline([("features", _features()), ("clf", clasificador)])


def _metricas(y_true, y_pred, clases) -> dict:
    rep = classification_report(y_true, y_pred, labels=clases, output_dict=True, zero_division=0)
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision_macro": precision_score(y_true, y_pred, average="macro", zero_division=0),
        "recall_macro": recall_score(y_true, y_pred, average="macro", zero_division=0),
        "f1_macro": f1_score(y_true, y_pred, average="macro", zero_division=0),
        "por_clase": {c: {k: rep[c][k] for k in ("precision", "recall", "f1-score", "support")} for c in clases},
        "matriz_confusion": confusion_matrix(y_true, y_pred, labels=clases).tolist(),
    }


def _graficar_matriz(matriz, clases, titulo, ruta):
    fig, ax = plt.subplots(figsize=(7.2, 6.4))
    m = np.array(matriz)
    ax.imshow(m, cmap="RdPu")
    ax.set_xticks(range(len(clases)), clases, rotation=55, ha="right", fontsize=9.5)
    ax.set_yticks(range(len(clases)), clases, fontsize=9.5)
    for i in range(len(clases)):
        for j in range(len(clases)):
            if m[i, j]:
                ax.text(j, i, int(m[i, j]), ha="center", va="center", fontsize=10,
                        color="white" if m[i, j] > m.max() / 2 else "black")
    ax.set_xlabel("Intención predicha", fontsize=10.5)
    ax.set_ylabel("Intención real", fontsize=10.5)
    ax.set_title(titulo, fontsize=10.5)
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)


def _eda(df: pd.DataFrame) -> dict:
    DIR_FIG.mkdir(parents=True, exist_ok=True)
    resumen = {"filas": int(len(df)), "clases": int(df["intencion"].nunique()),
               "duplicados_exactos": int(df.duplicated(["texto"]).sum()),
               "nulos": int(df.isna().sum().sum())}
    conteo = df["intencion"].value_counts()
    fig, ax = plt.subplots(figsize=(7, 4.2))
    conteo.sort_values().plot.barh(ax=ax, color="#C45C7A")
    ax.set_xlabel("Cantidad de mensajes")
    ax.set_title("Distribución de mensajes por intención (datos sintéticos)", fontsize=11); ax.tick_params(labelsize=10); ax.set_xlabel("Cantidad de mensajes", fontsize=10.5)
    fig.tight_layout(); fig.savefig(DIR_FIG / "eda_distribucion_clases.png", dpi=150); plt.close(fig)

    df = df.assign(n_palabras=df["texto"].str.split().str.len(), n_caracteres=df["texto"].str.len())
    resumen["palabras_por_mensaje"] = {k: float(v) for k, v in df["n_palabras"].describe().items()}
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.hist(df["n_palabras"], bins=range(1, int(df["n_palabras"].max()) + 2), color="#5E9EA0", edgecolor="white")
    ax.set_xlabel("Palabras por mensaje"); ax.set_ylabel("Frecuencia"); ax.set_title("Longitud de los mensajes")
    fig.tight_layout(); fig.savefig(DIR_FIG / "eda_longitud_mensajes.png", dpi=150); plt.close(fig)

    # términos más característicos por intención (frecuencia de palabras > 3 letras)
    from collections import Counter
    fig, axes = plt.subplots(4, 3, figsize=(9, 9.5)); axes = axes.ravel()
    top = {}
    for ax, clase in zip(axes, sorted(df["intencion"].unique())):
        c = Counter(w for t in df.loc[df["intencion"] == clase, "texto"]
                    for w in re.findall(r"[a-záéíóúñ]{4,}", t.lower()))
        mas = c.most_common(6)
        top[clase] = [w for w, _ in mas]
        ax.barh([w for w, _ in mas][::-1], [n for _, n in mas][::-1], color="#C45C7A")
        ax.set_title(clase, fontsize=10.5); ax.tick_params(labelsize=9.5)
    for ax in axes[len(top):]:
        ax.axis("off")
    fig.suptitle("Palabras más frecuentes por intención", fontsize=12)
    fig.tight_layout(); fig.savefig(DIR_FIG / "eda_terminos_por_intencion.png", dpi=150); plt.close(fig)
    resumen["terminos_frecuentes"] = top
    return resumen


def _hibrido(textos, modelo, reglas, umbral) -> list[str]:
    """Predicción del asistente completo (reglas + modelo de apoyo), como en producción."""
    salidas = []
    for t in textos:
        intencion, _, _ = intenciones.reconocer_por_reglas(t, reglas)
        if intencion is None:
            probas = modelo.predict_proba([t])[0]
            i = int(probas.argmax())
            intencion = str(modelo.classes_[i]) if probas[i] >= umbral else "fuera_de_alcance"
        salidas.append(intencion)
    return salidas


def main() -> dict:
    t0 = time.time()
    df = pd.read_csv(settings.DATASET_PATH)
    indep = pd.read_csv(settings.PRUEBA_INDEPENDIENTE_PATH)  # conjunto de DESARROLLO (sirve para ajustar umbral/reglas)
    final = pd.read_csv(settings.PRUEBA_FINAL_PATH)          # conjunto FINAL (no se usa para ajustar nada)
    eda = _eda(df)

    X, y, grupos = df["texto"], df["intencion"], df["plantilla_id"]
    clases = sorted(y.unique())
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEMILLA)
    idx_tr, idx_te = next(gss.split(X, y, grupos))
    X_tr, X_te, y_tr, y_te, g_tr = X.iloc[idx_tr], X.iloc[idx_te], y.iloc[idx_tr], y.iloc[idx_te], grupos.iloc[idx_tr]

    candidatos = {
        "Naive Bayes multinomial": _pipeline(MultinomialNB(alpha=0.1)),
        "Regresión logística": _pipeline(LogisticRegression(C=10, max_iter=2000)),
        "SVM lineal (calibrado)": _pipeline(CalibratedClassifierCV(LinearSVC(C=1.0), cv=3)),
        "Random Forest": _pipeline(RandomForestClassifier(n_estimators=200, random_state=SEMILLA, n_jobs=-1)),
    }
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEMILLA)
    comparacion = {}
    for nombre, pipe in candidatos.items():
        r = cross_validate(pipe, X_tr, y_tr, groups=g_tr, cv=cv, n_jobs=1,
                           scoring={"accuracy": "accuracy", "f1_macro": "f1_macro"})
        comparacion[nombre] = {"cv_accuracy_media": float(r["test_accuracy"].mean()), "cv_accuracy_desv": float(r["test_accuracy"].std()),
                               "cv_f1_macro_media": float(r["test_f1_macro"].mean()), "cv_f1_macro_desv": float(r["test_f1_macro"].std())}
        print(f"  CV {nombre:26s} acc={comparacion[nombre]['cv_accuracy_media']:.3f}±{comparacion[nombre]['cv_accuracy_desv']:.3f}  "
              f"f1={comparacion[nombre]['cv_f1_macro_media']:.3f}")

    mejor_nombre = max(comparacion, key=lambda n: comparacion[n]["cv_f1_macro_media"])
    print("Mejor por CV (F1 macro):", mejor_nombre)

    # Optimización de hiperparámetros para el modelo elegido (regresión logística o el mejor lineal)
    if mejor_nombre == "Regresión logística":
        base = _pipeline(LogisticRegression(max_iter=2000))
        rejilla = {"clf__C": [1, 10, 100], "features__caracteres__ngram_range": [(2, 4), (2, 5)]}
    elif mejor_nombre == "SVM lineal (calibrado)":
        base = _pipeline(CalibratedClassifierCV(LinearSVC(), cv=3))
        rejilla = {"clf__estimator__C": [0.3, 1, 3], "features__caracteres__ngram_range": [(2, 4), (2, 5)]}
    elif mejor_nombre == "Naive Bayes multinomial":
        base = _pipeline(MultinomialNB())
        rejilla = {"clf__alpha": [0.03, 0.1, 0.3, 1.0], "features__caracteres__ngram_range": [(2, 4), (2, 5)]}
    else:
        base = _pipeline(RandomForestClassifier(random_state=SEMILLA, n_jobs=-1))
        rejilla = {"clf__n_estimators": [200, 400], "clf__max_depth": [None, 40]}
    gs = GridSearchCV(base, rejilla, cv=cv, scoring="f1_macro", n_jobs=1, refit=True)
    gs.fit(X_tr, y_tr, groups=g_tr)
    modelo = gs.best_estimator_
    print("Mejores hiperparámetros:", gs.best_params_, f"(F1 macro CV={gs.best_score_:.3f})")

    pred_te = modelo.predict(X_te)
    pred_ind = modelo.predict(indep["texto"])
    reglas = {k: [p.strip() for p in v.split(";") if p.strip()] for k, v in REGLAS_INTENCION.items()}
    pred_reglas = []
    for t in indep["texto"]:
        i, _, _ = intenciones.reconocer_por_reglas(t, reglas)
        pred_reglas.append(i or "fuera_de_alcance")
    # El umbral de confianza se elige SOLO con el conjunto de desarrollo.
    umbrales = [0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60]
    acc_umbral = {u: accuracy_score(indep["intencion"], _hibrido(indep["texto"], modelo, reglas, u)) for u in umbrales}
    umbral = max(umbrales, key=lambda u: (acc_umbral[u], u))
    print("Exactitud del asistente por umbral (desarrollo):", {u: round(a, 3) for u, a in acc_umbral.items()}, "-> elegido", umbral)
    pred_hibrido = _hibrido(indep["texto"], modelo, reglas, umbral)

    pred_f_ml = modelo.predict(final["texto"])
    pred_f_reglas = [(intenciones.reconocer_por_reglas(t, reglas)[0] or "fuera_de_alcance") for t in final["texto"]]
    pred_f_hib = _hibrido(final["texto"], modelo, reglas, umbral)
    m_f_ml, m_f_reglas, m_f_hib = (_metricas(final["intencion"], p, clases) for p in (pred_f_ml, pred_f_reglas, pred_f_hib))
    errores_final = [{"texto": t, "real": r, "modelo": p, "asistente": h} for t, r, p, h in
                     zip(final["texto"], final["intencion"], pred_f_ml, pred_f_hib) if r != p or r != h]
    _graficar_matriz(m_f_hib["matriz_confusion"], clases, "Matriz de confusión – prueba FINAL (asistente reglas + ML)", DIR_FIG / "matriz_confusion_final_asistente.png")
    _graficar_matriz(m_f_ml["matriz_confusion"], clases, "Matriz de confusión – prueba FINAL (modelo ML solo)", DIR_FIG / "matriz_confusion_final_modelo.png")

    m_te = _metricas(y_te, pred_te, clases)
    m_ind = _metricas(indep["intencion"], pred_ind, clases)
    m_reglas = _metricas(indep["intencion"], pred_reglas, clases)
    m_hib = _metricas(indep["intencion"], pred_hibrido, clases)
    errores = [{"texto": t, "real": r, "modelo": p, "asistente": h} for t, r, p, h in
               zip(indep["texto"], indep["intencion"], pred_ind, pred_hibrido) if r != p or r != h]

    _graficar_matriz(m_te["matriz_confusion"], clases, "Matriz de confusión – partición de prueba (por plantilla)", DIR_FIG / "matriz_confusion_prueba.png")
    _graficar_matriz(m_ind["matriz_confusion"], clases, "Matriz de confusión – prueba independiente (modelo ML)", DIR_FIG / "matriz_confusion_independiente.png")
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    nombres = list(comparacion)
    ax.bar(np.arange(len(nombres)) - 0.2, [comparacion[n]["cv_accuracy_media"] for n in nombres], 0.4, label="Exactitud (CV)", color="#C45C7A")
    ax.bar(np.arange(len(nombres)) + 0.2, [comparacion[n]["cv_f1_macro_media"] for n in nombres], 0.4, label="F1 macro (CV)", color="#5E9EA0")
    ax.set_xticks(range(len(nombres)), nombres, rotation=12, fontsize=9.5); ax.set_ylim(0, 1.05); ax.legend(fontsize=9.5); ax.tick_params(axis="y", labelsize=9.5); ax.set_title("Comparación de modelos (validación cruzada por plantilla)", fontsize=10.5)
    fig.tight_layout(); fig.savefig(DIR_FIG / "comparacion_modelos.png", dpi=150); plt.close(fig)

    settings.MODELO_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(modelo, settings.MODELO_PATH)
    resultado = {
        "fecha_entrenamiento": datetime.now().isoformat(timespec="seconds"),
        "versiones": {"python": sys.version.split()[0], "scikit_learn": sklearn.__version__, "pandas": pd.__version__},
        "datos": {"origen": "SINTÉTICO (plantillas inventadas para este proyecto)", **eda,
                  "entrenamiento": int(len(X_tr)), "prueba": int(len(X_te)), "prueba_desarrollo": int(len(indep)), "prueba_final": int(len(final)),
                  "clases_lista": clases},
        "comparacion_cv": comparacion, "modelo_elegido": mejor_nombre,
        "mejores_hiperparametros": {k: str(v) for k, v in gs.best_params_.items()},
        "cv_f1_macro_modelo_final": float(gs.best_score_),
        "particion_prueba": m_te, "prueba_independiente_modelo": m_ind,
        "prueba_independiente_solo_reglas": m_reglas, "prueba_independiente_asistente_reglas_mas_ml": m_hib,
        "errores_prueba_independiente": errores,
        "exactitud_por_umbral_desarrollo": {str(u): a for u, a in acc_umbral.items()},
        "prueba_final": {"n": int(len(final)), "modelo_ml": m_f_ml, "solo_reglas": m_f_reglas, "asistente_reglas_mas_ml": m_f_hib,
                         "errores": errores_final},
        "umbral_confianza": umbral,
        "segundos_entrenamiento": round(time.time() - t0, 1),
    }
    settings.METRICAS_PATH.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    for etiqueta, m in [("Partición de prueba", m_te), ("Desarrollo (ML)", m_ind),
                        ("Desarrollo (solo reglas)", m_reglas), ("Desarrollo (reglas+ML)", m_hib)]:
        print(f"{etiqueta:36s} acc={m['accuracy']:.3f} prec={m['precision_macro']:.3f} rec={m['recall_macro']:.3f} f1={m['f1_macro']:.3f}")
    return resultado


if __name__ == "__main__":
    main()
