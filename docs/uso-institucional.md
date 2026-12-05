# Uso institucional y educativo

Alianza Índigo Neurodivergente A.C. — producción audiovisual no comercial, materiales didácticos, accesibilidad, comunicación institucional y divulgación.

Los nueve proyectos están incluidos como submódulos fijados a commits exactos. La biblioteca de texto se construye sobre los archivos originales; no se reemplazan sus técnicas ni sus fuentes por resúmenes. Mantener las fuentes intactas, y trabajar en copias para adaptar el mensaje, marca y material propios.

```sh
git clone --recurse-submodules https://github.com/Alianza-Indigo/audiovisual-director-pro.git
cd audiovisual-director-pro
python scripts/library.py index
python scripts/library.py search "motion graphics"
```

La prueba Native engine integration valida los renderizadores originales por separado. Los ejemplos de Lemo y MG usan una escena de prueba propia; los otros motores renderizan fragmentos silenciosos de sus escenas de ejemplo. La verificación técnica no sustituye una revisión visual. No publicar ni distribuir los archivos multimedia de ejemplo como producto propio.
