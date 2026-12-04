# Terra Cresta: guardado de récords

Extensión independiente del núcleo de va7deo y sus colaboradores. Integración
realizada en 2026 por J. M. Artés con asistencia de OpenAI Codex.

El motor `rtl/jtframe_hiscore.v` procede de la adaptación para JTFRAME
del motor de Alan Steremberg y Jim Gregory, obtenido del núcleo Bagman.
Se conservan sus avisos y licencia GPL-3.0-or-later. Los avisos de los autores
del núcleo y sus componentes permanecen en sus archivos originales.

## Alcance y artefacto de referencia

El perfil habilita el set `terracre` e incluye puntuación y nombre. No se
extiende la validación a otras variantes del núcleo ni se acredita una
regresión exhaustiva de audio.

La corrección gráfica aborda líneas de píxeles parpadeantes en los bordes de
tuberías y losetas durante el desplazamiento del paisaje. El diseño y las
comprobaciones de temporización se describen a continuación.

RBF publicado: `releases/TerraCresta_Hiscore.rbf`.
SHA-256: `d5529c2e14c50511651ade82951efabd458866c11f2271e555ff4480282b2496`.
La revisión de hardware corresponde al commit
`cadf60560d0742aac76d8b7d9e99dcd9104cebb1`.
Se incluye el checksum y la evidencia temporal en `releases/`.

## Integración

Se reutiliza el motor mediante IOCTL 5 (configuración) y 6 (NVRAM, 75 bytes).
El adaptador adquiere el bus mediante BR/BG/BGACK y accede al puerto A de
la RAM principal; conserva el puerto B utilizado por los sprites. Mantiene
la escritura durante la transacción para garantizar un flanco efectivo de
RAM aunque la petición llegue con el reloj de RAM ya alto.

Los rangos proceden de `plugins/hiscore/hiscore.dat` de MAME: `020246/0046`,
`02028C/0004` y un byte auxiliar. El descriptor auxiliar usa `02028E=50`,
en lugar de `020248=50`: la ROM copia el récord a `02028C` en PC `000148`,
después de inicializar los cinco nombres en la rutina `003EE6`. Evita aceptar
una tabla parcialmente inicializada. La firma de inicialización y la
garantía de un flanco efectivo de escritura son requisitos independientes.

## Corrección gráfica y temporización

Los relojes de 4, 6, 8 y 16 MHz se usaban como relojes reales de RAM y CPU
sin restricciones de generación. Declarar su relación con el PLL de 96 MHz
reveló una ruta de fondo con −5,424 ns de setup en el modelo lento de 100 °C.

La revisión carga expresamente `terracresta.sdc` y describe los pulsos reales
de los divisores, sin cambiar sus frecuencias. Los demás ajustes separan
las rutas que la auditoría completa encontró después:

- El byte de RAM leído por Hiscore se registra antes del comparador y se
  confirma junto al dato válido. La dirección final de cada bloque también
  se registra, antes de que los estados que la consumen puedan alcanzarse.
- Las lecturas y escrituras del puente Z80 se capturan dos ciclos de sistema
  después de su flanco, dentro de la misma fase de bus. Se conserva el valor
  del latch de sonido y la prioridad de las escrituras coincidentes del 68000.
- Dirección, dato y validez del píxel de sprite se registran antes de escribir
  el búfer. Un bypass del píxel pendiente conserva el mismo contenido visible
  en cada ciclo, sin cambiar los estados ni la cadencia del dibujo. Una copia
  del identificador de sprite separa la carga de la ROM de la de la paleta.
- Las excepciones multiciclo corresponden a enables y handshakes comprobados.
  La dirección de programación de ROM dispone de dos ciclos por el protocolo
  HPS y solo se restringe ese puerto de escritura; no se relajan las lecturas
  de la CPU. El hold original se conserva en las excepciones.

La comprobación SDC del sonido verifica cobertura de cada bit lógico y acepta
las réplicas y los registros retimados. No exige una cantidad física fija:
el ajuste publicado representa 34 bits lógicos con 44 registros físicos.

El RBF publicado se generó con Quartus 19.1.0 Build 670 Lite Edition y se
reanalizó después de corregir esa comprobación, sin cambiar el ajuste físico.
Todos los márgenes publicados son no negativos: mínimo setup **+0,664 ns**,
mínimo hold **+0,012 ns**; setup del reloj principal a 100 °C **+0,789 ns**.
La auditoría encuentra cero destinos negativos de setup y hold. Persisten
avisos de rutas sin restricciones del diseño; no se afirma que esté
completamente restringido ni que el informe sustituya las pruebas físicas.
El proyecto original registra Quartus 20.1.1: no se presupone identidad del
enrutado físico con el RBF oficial de 2022.

## Verificación de las modificaciones

`support/compilar_terracresta.ps1` ejecuta modelos de protocolo y equivalencia
y exige que la auditoría temporal no publique márgenes negativos. La revisión
de referencia se analizó con Quartus 19.1.0 Build 670 Lite Edition.

Los modelos pueden ejecutarse sin síntesis ni ajuste:

```powershell
powershell -ExecutionPolicy Bypass -File support/compilar_terracresta.ps1 -ValidateOnly -NoPause
```

Los modelos requieren Python 3; la prueba de cobertura usa Tcl mediante
`tkinter`, incluido en la instalación habitual de Python para Windows.
Comprueban la fase del Z80, 3.072 transacciones Hiscore, 10.000 ciclos de
sprites en 272 direcciones, prioridades del latch y flancos del OPL, el
protocolo HPS y el descriptor registrado. La cobertura Tcl se prueba con el
inventario post-fit y retirando cada bit lógico. Son modelos de protocolo y
equivalencia de interfaces; no simulan CPU completa ni retardos de FPGA.

[Índice de puntuaciones](README.md).
