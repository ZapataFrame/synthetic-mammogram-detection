<img src="https://www.cinvestav.mx/Portals/_default/skins/cinvestav2020v2/img/logocinves_tamaulipas.png" alt="Image" height="70"/>

# Detección de imágenes mastográficas sintéticas: Un método ligero a partir de la transición piel-fondo
---
    
[![Articulo](https://img.shields.io/badge/Artículo-279c92?style=for-the-badge&logo=google-docs&logoColor=white)](#)
[![Notebooks](https://img.shields.io/badge/Notebooks-007269?style=for-the-badge&logo=jupyter&logoColor=white)](#)
[![Modelos](https://img.shields.io/badge/Modelos-6b8a86?style=for-the-badge&logo=huggingface&logoColor=white)](#)
[![Datasets](https://img.shields.io/badge/Datasets-6c8dc7?style=for-the-badge&logo=googledrive&logoColor=white)](#)
[![Outputs](https://img.shields.io/badge/Outputs-345b91?style=for-the-badge&logo=google-docs&logoColor=white)](#)

Autores

- Diego Eduardo Zapata Aguilar
- José Juan García Hernández
- Edwyn Javier Aldana Bobadilla

<img src="https://placehold.co/50x50" width="50" height="50" style="border-radius:50%; vertical-align:middle;">

---

## Resumen

El uso creciente de modelos generativos para producir mastografías sintéticas — con aplicaciones potenciales como el aumento de datos y la educación médica — ha introducido riesgos relacionados con la autenticidad, trazabilidad y confiabilidad de las imágenes empleadas en el ámbito clínico y de investigación.
Ante esto, resulta necesario contar con mecanismos capaces de distinguir entre mastografías reales y generadas artificialmente.
Sin embargo, clasificar imágenes médicas completas mediante aprendizaje automático o profundo suele ser computacionalmente costoso.

Este trabajo evalúa si la región de transición entre la piel y el fondo de una mastografía contiene información suficiente para distinguir imágenes reales de sintéticas, proponiendo un método ligero de clasificación basado en pequeñas porciones extraídas de dicha región, en lugar de la imagen completa.
Para evaluarlo se diseñó un flujo de preprocesamiento con tres posibles puntos de entrada según el formato y la resolución de origen, con el objetivo de normalizar las condiciones entre conjuntos de datos heterogéneos.

Se entrenaron y compararon distintos clasificadores clásicos; entre ellos, Random Forest obtuvo el mejor desempeño, con una exactitud interna de hasta 97.02\% y una sensibilidad elevada en la mayoría de los conjuntos evaluados de forma independiente.
Los resultados son consistentes con la hipótesis de que la región de transición piel-fondo contiene información discriminativa suficiente para la clasificación,
y sugieren además que factores como el formato de origen, el preprocesamiento aplicado y el fabricante del equipo de adquisición influyen de forma importante en la capacidad de generalización.

---

## ⚙️ Generadores y Modelos

| Generador | Notebook de Generación |
| :--- | :--- |
| **MAM-E** | [📓 Ver Notebook](path/to/notebook_mame) |
| **MAMBO** | [📓 Ver Notebook](path/to/notebook_mambo) |
| **MammoGANesis** | [📓 Ver Notebook](path/to/notebook_mammoganesis) |
| **MONAI** | [💾 Dataset MONAI](path/to/dataset_monai) |

---

## Datasets Utilizados

| Conjunto de Datos | Link |
| :--- | :--- |
| VinDr-Mammo | [🔗 Dataset](path/to/vindr) |
| INbreast | [🔗 Dataset](path/to/inbreast_dicom) |
| DMID | [🔗 Dataset](path/to/dmid) |
| NLBS | [🔗 Dataset](path/to/nlbs_dicom) |
| CSAW-M | [🔗 Dataset](path/to/csaw_dicom) |
| Original | [🔗 Dataset](path/to/original) |
| INbreast-PNG | [🔗 Dataset](path/to/inbreast_png) |
| NLBS-PNG | [🔗 Dataset](path/to/nlbs_png) |
| CSAW-M-PNG | [🔗 Dataset](path/to/csaw_png) |

---

## Experimentos y Resultados

Se evaluaron 5 configuraciones experimentales (Ex1–Ex5), combinando distintos conjuntos de datos de entrenamiento para analizar el impacto del formato de origen y el fabricante del equipo en los modelos (SVM Lineal, SVM RBF, Random Forest y MLP).

| Experimento | Modelos | Métricas |
| :---: | :---: | :---: |
| **Ex1** | [Modelos](path/to/models_ex1) | [Métricas](path/to/outputs_ex1) |
| **Ex2** | [Modelos](path/to/models_ex2) | [Métricas](path/to/outputs_ex2) |
| **Ex3** | [Modelos](path/to/models_ex3) | [Métricas](path/to/outputs_ex3) |
| **Ex4** | [Modelos](path/to/models_ex4) | [Métricas](path/to/outputs_ex4) |
| **Ex5** | [Modelos](path/to/models_ex5) | [Métricas](path/to/outputs_ex5) |

---

## 📖 Citación

```bibtex
@article{
}
```
