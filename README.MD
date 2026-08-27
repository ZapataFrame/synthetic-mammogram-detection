<img src="./assets/cinvestav-tamaulipas.png" alt="Logo cinvestav" height="70"/>

# Detección de imágenes mastográficas sintéticas: Un método ligero a partir de la transición piel-fondo

<div align="center">

[![Articulo](https://img.shields.io/badge/Artículo-279c92?style=for-the-badge&logo=google-docs&logoColor=white)](#)
[![Notebooks](https://img.shields.io/badge/Notebooks-007269?style=for-the-badge&logo=jupyter&logoColor=white)](#)
[![Modelos](https://img.shields.io/badge/Modelos-6b8a86?style=for-the-badge&logo=huggingface&logoColor=white)](#)
[![Datasets](https://img.shields.io/badge/Datasets-6c8dc7?style=for-the-badge&logo=googledrive&logoColor=white)](#)
[![Outputs](https://img.shields.io/badge/Outputs-345b91?style=for-the-badge&logo=google-docs&logoColor=white)](#)

<br>
    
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
| **MAM-E** | [Ver Notebook](path/to/notebook_mame) |
| **MAMBO** | [Ver Notebook](path/to/notebook_mambo) |
| **MammoGANesis** | [Ver Notebook](path/to/notebook_mammoganesis) |
| **MONAI** | [Dataset MONAI](path/to/dataset_monai) |

---

## Datasets Utilizados

| Conjunto de Datos | Link |
| :--- | :--- |
| VinDr-Mammo | [Dataset](path/to/vindr) |
| INbreast | [Dataset](path/to/inbreast_dicom) |
| DMID | [Dataset](path/to/dmid) |
| NLBS | [Dataset](path/to/nlbs_dicom) |
| CSAW-M | [Dataset](path/to/csaw_dicom) |
| Original | [Dataset](path/to/original) |
| INbreast-PNG | [Dataset](path/to/inbreast_png) |
| NLBS-PNG | [Dataset](path/to/nlbs_png) |
| CSAW-M-PNG | [Dataset](path/to/csaw_png) |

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

<img src="./assets/pipeline.svg" alt="Pipeline" />

<!--Imagen utilizada: Generador:MAM-E Nombre:mammo_Siemens_CC_seed112137_20260602-180007_rectified -->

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
