# Detección de Imágenes Médicas Generadas Artificialmente
 
Clasificación de mastografías reales vs. sintéticas a partir de la región de transición piel–fondo, usando SVM Lineal, SVM RBF, Random Forest y MLP.
 
Proyecto de estadía realizado en Cinvestav, Unidad Tamaulipas.
 
## Estructura
 
- **`Notebooks/Dataset/`** — Preprocesamiento, entrenamiento y evaluación de los clasificadores.
- **`Notebooks/Generadores/`** — Generación de mastografías sintéticas con MAM-E, MAMBO y MammoGANesis.
- **`Scripts/`** — Utilidades variadas.
- **`Resultados/Datasets_preprocesados/`** — Datos preprocesados (reales y sintéticos, por generador y umbral de fondo).
- **`Resultados/Experimentos/`** — Configuración y métricas de los 5 experimentos (Ex1–Ex5), cada uno con distinta combinación de conjuntos de entrenamiento. 
