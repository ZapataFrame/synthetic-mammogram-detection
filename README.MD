<img src="./assets/cinvestav-tamaulipas.png" alt="Logo cinvestav" height="70"/>

<div align="center">

# Detección de imágenes mastográficas sintéticas: Un método ligero a partir de la transición piel-fondo

[![Articulo](https://img.shields.io/badge/Artículo-007269?style=for-the-badge&logo=google-docs&logoColor=white)](#)
[![Notebooks](https://img.shields.io/badge/Notebooks-279c92?style=for-the-badge&logo=jupyter&logoColor=white)](./Notebooks)
[![Modelos](https://img.shields.io/badge/Modelos-6b8a86?style=for-the-badge&logo=huggingface&logoColor=white)](https://huggingface.co/datasets/diego-zapata/synthetic-mammogram-detection)
[![Datasets](https://img.shields.io/badge/Datasets-6c8dc7?style=for-the-badge&logo=huggingface&logoColor=white)](https://huggingface.co/datasets/diego-zapata/synthetic-mammogram-detection-dataset)
[![Outputs](https://img.shields.io/badge/Outputs-345b91?style=for-the-badge&logo=google-docs&logoColor=white)](./Resultados/Experimentos)

[![Diego Eduardo Zapata Aguilar](https://custom-icon-badges.demolab.com/badge/Diego%20Eduardo%20Zapata%20Aguilar-345b91?style=flat&logo=person&logoColor=white&labelColor=345b91)](https://www.linkedin.com/in/diego-eduardo-zapata-aguilar-a645823aa/)
[![José Juan García Hernández](https://custom-icon-badges.demolab.com/badge/José%20Juan%20García%20Hernández-345b91?style=flat&logo=person&logoColor=white&labelColor=345b91)](https://www.cinvestav.mx/investigacion/directorio-de-investigacion/jos233-juan-garc237a-hern225ndez)
[![Edwyn Javier Aldana Bobadilla](https://custom-icon-badges.demolab.com/badge/Edwyn%20Javier%20Aldana%20Bobadilla-345b91?style=flat&logo=person&logoColor=white&labelColor=345b91)](https://www.cinvestav.mx/tamps/investigacion/directorio-de-investigacion/edwyn-javier-aldana-bobadilla)
</div>

---

## Resumen

El uso creciente de modelos generativos para producir mastografías sintéticas — con aplicaciones potenciales como el aumento de datos y la educación médica — ha introducido riesgos relacionados con la autenticidad, trazabilidad y confiabilidad de las imágenes empleadas en el ámbito clínico y de investigación.
Ante esto, resulta necesario contar con mecanismos capaces de distinguir entre mastografías reales y generadas artificialmente.
Sin embargo, clasificar imágenes médicas completas mediante aprendizaje automático o profundo suele ser computacionalmente costoso.

Este trabajo evalúa si la región de transición entre la piel y el fondo de una mastografía contiene información suficiente para distinguir imágenes reales de sintéticas, proponiendo un método ligero de clasificación basado en pequeñas porciones extraídas de dicha región, en lugar de la imagen completa.
Para evaluarlo se diseñó un flujo de preprocesamiento con tres posibles puntos de entrada según el formato y la resolución de origen, con el objetivo de normalizar las condiciones entre conjuntos de datos heterogéneos.

Se entrenaron y compararon distintos clasificadores clásicos; entre ellos, Random Forest obtuvo el mejor desempeño, con una exactitud interna de hasta 97.02% y una sensibilidad elevada en la mayoría de los conjuntos evaluados de forma independiente.
Los resultados son consistentes con la hipótesis de que la región de transición piel-fondo contiene información discriminativa suficiente para la clasificación,
y sugieren además que factores como el formato de origen, el preprocesamiento aplicado y el fabricante del equipo de adquisición influyen de forma importante en la capacidad de generalización.

---

## Generadores

| Generador | Notebook de Generación |
| :--- | :--- |
| **MAM-E** | [Notebook](./Notebooks/Generadores/MAM-E.ipynb) |
| **MAMBO** | [Notebook](./Notebooks/Generadores/Mambo.ipynb) |
| **MammoGANesis** | [Notebook](./Notebooks/Generadores/MammoGANesis.ipynb) |

---

## Datasets Utilizados

| Conjunto de Datos | Link |
| :--- | :--- |
| VinDr-Mammo | [Dataset](https://www.physionet.org/content/vindr-mammo/1.0.0/) |
| INbreast | [Dataset](https://www.kaggle.com/datasets/ramanathansp20/inbreast-dataset) |
| DMID | [Dataset](https://doi.org/10.6084/m9.figshare.24522883) |
| NLBS | [Dataset](https://doi.org/10.1038/s41597-025-05866-0) |
| CSAW-M | [Dataset](https://figshare.com/s/65bfb8f90a454207a275) |
| Original | [Dataset](path/to/original) |
| INbreast-PNG | [Dataset](https://www.kaggle.com/datasets/orvile/inbreast-png-dataset7) |
| DMID-PNG | [Dataset](https://www.kaggle.com/datasets/orvile/dmid-breast-cancer-mammography-dataset-png) |
| CSAW-M-PNG | [Dataset](https://figshare.com/s/65bfb8f90a454207a275) |
| MONAI | [Dataset](https://huggingface.co/datasets/SinKove/synthetic_mammography_csaw) |

---

## Preprocesamiento

La finalidad es obtener una matriz de píxeles que capture la información de la transición entre el tejido mamario y el fondo.
Para lograr esto, se utiliza la librería OpenCV y SciPy.

1. A partir de la imagen original se obtiene una máscara binaria mediante un umbral, con el fin de separar el tejido mamario del fondo.
2. Se detectan sus contornos y se selecciona el de objeto de mayor área
3. Se rellena el interior de dicho contorno para obtener una máscara sólida del objeto de interés.
4. Se realiza la extracción del borde del objeto de interés.
5. Con los puntos decimados y ordenados, se obtiene la representación mediante una B-spline.
6. Se obtienen las coordenadas de los puntos sobre el borde, así como el valor de su derivada, con el fin de calcular la recta tangente en cada punto. A dicha tangente se le aplica una rotación de 90° para obtener, en cada punto, la dirección normal, garantizando así que el muestreo capture siempre la transición entre el fondo y el tejido de forma perpendicular al borde.
7. Se realiza un remapeo de los píxeles a lo largo del borde sobre la imagen original, utilizando la dirección normal calculada para muestrear una banda de píxeles alrededor de la curva, obteniendo así la representación rectificada del borde.
8. Se dividen las imágenes rectificadas en bloques de tamaño fijo, con el objetivo de generar los conjuntos de datos finales utilizados para el entrenamiento de los modelos.

**Notebook:** [Preprocesamiento](./Notebooks/Preprocesamiento.ipynb)

<div align="center">
<img src="./assets/pipeline.svg" alt="Pipeline" />
</div>
---

## Experimentos y Resultados

Se evaluaron 5 configuraciones experimentales (Ex1–Ex5), combinando distintos conjuntos de datos de entrenamiento para analizar el impacto del formato de origen y el fabricante del equipo en los modelos (SVM Lineal, SVM RBF, Random Forest y MLP).

> **Notebooks:** [Entrenamiento](./Notebooks/Entrenamiento.ipynb) | [Evaluación](./Notebooks/Evaluación.ipynb)

| Experimento | Modelos | Métricas |
| :---: | :---: | :---: |
| **Ex1** | [Modelos](https://huggingface.co/diego-zapata/synthetic-mammogram-detection/tree/main/Ex1_vindr_nlbs_vs_mame_mammoganesis) | [Métricas](./Resultados/Experimentos/Ex1_vindr_nlbs_vs_mame_mammoganesis) |
| **Ex2** | [Modelos](https://huggingface.co/diego-zapata/synthetic-mammogram-detection/tree/main/Ex2_vindr_inbreast_nlbs_original_vs_mame_mammoganesis) | [Métricas](./Resultados/Experimentos/Ex2_vindr_inbreast_nlbs_original_vs_mame_mammoganesis) |
| **Ex3** | [Modelos](https://huggingface.co/diego-zapata/synthetic-mammogram-detection/tree/main/Ex3_vindr_inbreast_nlbs_original_vs_mameth0_mammoganesis) | [Métricas](./Resultados/Experimentos/Ex3_vindr_inbreast_nlbs_original_vs_mameth0_mammoganesis) |
| **Ex4** | [Modelos](https://huggingface.co/diego-zapata/synthetic-mammogram-detection/tree/main/Ex4_vindr_nlbs_original_csaw-m_vs_mameth0_mambo_mammoganesis) | [Métricas](./Resultados/Experimentos/Ex4_vindr_nlbs_original_csaw-m_vs_mameth0_mambo_mammoganesis) |
| **Ex5** | [Modelos](https://huggingface.co/diego-zapata/synthetic-mammogram-detection/tree/main/Ex5_vindr_inbreast_nlbs_original_csaw-m_vs_mameth0_mammoganesis_monai) | [Métricas](./Resultados/Experimentos/Ex5_vindr_inbreast_nlbs_original_csaw-m_vs_mameth0_mammoganesis_monai) |

---

## Citación

```bibtex
@article{
}
```
