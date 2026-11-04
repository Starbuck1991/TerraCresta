# Terra Cresta: guardado de récords

Extensión independiente del núcleo de va7deo y sus colaboradores. Integración
realizada en 2026 por J. M. Artés con asistencia de OpenAI Codex.

El motor `rtl/jtframe_hiscore.v` procede de nuestra adaptación para JTFRAME
del motor de Alan Steremberg y Jim Gregory, obtenido del núcleo Bagman.
Se conservan sus avisos y licencia GPL-3.0-or-later. Los avisos de los autores
del núcleo y sus componentes permanecen en sus archivos originales.

## Uso y validación

Usar `releases/Terra Cresta (Hiscore).mra` con `TerraCresta_Hiscore.rbf`.
Activar `Autosave Hiscores` y abrir el OSD para guardar si hay cambios.
J. M. Artés confirmó físicamente el guardado y la restauración de puntuación
y nombre el 4 de noviembre de 2026. Solo se ha validado el set `terracre`.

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
una tabla parcialmente inicializada. El primer intento de cambiar solo
este validador no resolvió el fallo; fue necesaria la corrección de escritura.

## Compilación

`support/compilar_terracresta.ps1` utiliza Quartus 19.1 de la instalación local.
Prepara las fuentes fuera de Dropbox y excluye bases de datos y salidas previas:
Quartus había abortado dentro de Dropbox con `DBM_PDB::delete_file` en el fitter.
La sincronización como causa del bloqueo no se ha demostrado. El script genera
el RBF en la carpeta padre de las fuentes. No incluye ni distribuye ROM.
