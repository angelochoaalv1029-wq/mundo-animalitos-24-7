# Mundo Animalitos 24/7

Proyecto para producir y programar videos infantiles en YouTube desde GitHub Actions, sin depender de que tu computadora esté encendida.

## Formato de producción actual
- Prepara 3 videos verticales cortos y 1 video horizontal por ejecución diaria.
- Crea cuentos por escenas con fondos cambiantes, personajes 2D que se mueven, boca animada y diálogos con voces distintas en español (Edge TTS).
- Declara el contenido como creado para niños durante la subida a YouTube.
- Programa las publicaciones como privadas con fecha de publicación.
- Se ejecuta en la nube con GitHub Actions.

**Límites reales:** esta versión usa animación 2D programática, no animación 3D ni generación cinematográfica por IA. Los movimientos son sencillos y los diálogos se sintetizan con Edge TTS; depende de un servicio externo. La nueva versión aún debe pasar una ejecución de prueba antes de considerarse validada. GitHub Actions y YouTube API tienen cuotas y límites; esto no equivale a generación ilimitada garantizada.

## Configuración necesaria
1. En Google Cloud crea un proyecto y habilita **YouTube Data API v3**.
2. Configura OAuth para una aplicación de escritorio y autoriza el canal de YouTube correcto.
3. Descarga el JSON OAuth y guárdalo localmente como `client_secret.json` en la carpeta del proyecto (no lo subas a GitHub).
4. En tu computadora instala dependencias con `pip install -r requirements.txt` y ejecuta `python scripts/get_youtube_token.py`. Autoriza el canal correcto en la ventana del navegador.
5. Copia los tres valores que imprime el programa a **Settings → Secrets and variables → Actions → New repository secret**:
   - `YOUTUBE_CLIENT_ID`
   - `YOUTUBE_CLIENT_SECRET`
   - `YOUTUBE_REFRESH_TOKEN`
6. En **Actions**, habilita los workflows si GitHub lo solicita.

No compartas contraseñas, tokens ni archivos de credenciales. Los secretos van únicamente en GitHub Actions Secrets.

## Horarios
Zona horaria: `America/Chihuahua`. Publicaciones programadas para las 10:00, 13:00, 16:00 y 18:00 hora local. Se pueden modificar en `src/main.py`.

## Ejecutar manualmente
Abre **Actions → Mundo Animalitos - producción diaria → Run workflow**.

La declaración de contenido infantil no garantiza que YouTube incluya los videos en YouTube Kids; esa decisión la toma YouTube.


<!-- render-test-trigger -->
