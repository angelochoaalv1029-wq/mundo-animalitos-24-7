# ¿Sabías Que? — canal de descubrimientos

Este repositorio ahora produce contenido de curiosidades, ciencia, naturaleza, historia y espacio para el canal de YouTube existente. La antigua temática infantil queda retirada del flujo de producción.

## Producción
- 3 Shorts verticales y un video recopilatorio diario.
- Narración en español latino con Edge TTS.
- Varias fotografías reales por video, descargadas desde Wikimedia Commons.
- Solo se aceptan imágenes con licencias CC0, dominio público, CC BY o CC BY-SA; se agregan atribuciones en la descripción del video.
- Cada escena tiene una fotografía diferente, movimiento lento tipo Ken Burns, texto en pantalla y narración.
- Fuentes informativas incluidas en la descripción.
- Categoría Educación; no se declara contenido creado para niños.
- GitHub Actions produce desde la nube, no requiere que la computadora esté encendida.

## Automatización
El workflow corre diariamente a las 08:00 de Chihuahua y programa publicaciones privadas para las 10:00, 13:00, 16:00 y 18:00 hora local. Un push a main ejecuta únicamente una prueba de render sin publicar. El lanzamiento manual también inicia en modo de prueba por defecto.

## Secretos requeridos
En Settings → Secrets and variables → Actions deben existir:
- YOUTUBE_CLIENT_ID
- YOUTUBE_CLIENT_SECRET
- YOUTUBE_REFRESH_TOKEN

No guardes credenciales en el repositorio ni las compartas en mensajes.

## Importante antes de monetizar
La automatización no garantiza vistas ni ingresos. Los hechos deben revisarse y las fuentes comprobarse. Wikimedia Commons puede no tener una imagen reutilizable para cada búsqueda; en ese caso la ejecución falla de forma visible en vez de descargar material sin licencia. Las imágenes se usan según sus licencias y se atribuyen. El canal debe cambiar manualmente nombre, descripción, foto y banner en YouTube Studio para reflejar la nueva marca.

## Prueba
En Actions → Descubrimientos - producción diaria → Run workflow, deja dry_run=true para crear una muestra sin subirla. Revisa el artefacto antes de habilitar publicaciones.
