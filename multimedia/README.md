# Banco multimedia de Píxel Feroz (PF-127)

El repositorio es público: solo se guardan referencias, fichas y código. Los
binarios se descargan en el runner; no se suben al repositorio ni se publican
vídeos automáticamente.

## Dos categorías

- `catalogo_pf127.json`: recursos CC BY documentados, asociados al tema exacto.
  Las fotografías de hardware son contexto, no prueba de una función de software.
- `fuentes_pf127.json`: páginas de titulares y kits de prensa para descubrir
  candidatos. Estar en una página oficial no equivale a permiso de reutilización.
  El inventario nunca cambia un candidato a aprobado automáticamente.

## Incorporar capturas propias o autorizadas

Usar el secret existente `PF_IMAGENES_JSON`, en **Settings > Secrets and
variables > Actions**. No pegar URLs privadas o tokens en commits públicos.
El objeto JSON tiene como clave el ID original del tema y como valor una lista
de fichas. Ejemplo de estructura (los valores de ejemplo no son recursos reales):

```json
{
  "pf-nav26-minecraft-frostbite": [
    {
      "url": "https://servidor-autorizado.example/captura.png",
      "derechos_confirmados": true,
      "origen": "propio",
      "credito": "Autor real",
      "fuente_publica": "https://www.minecraft.net/en-us/usage-guidelines",
      "juego": "minecraft",
      "tipo_material": "captura_real",
      "etiquetas": ["frostbite", "bolas de hielo"],
      "licencia_url": "https://www.minecraft.net/en-us/usage-guidelines"
    }
  ]
}
```

Solo declarar derechos confirmados si realmente se dispone de permiso o una
licencia aplicable. Capturas de gameplay propio deben corresponder a la versión
y al contenido que narra el vídeo. No utilizar material ajeno sin permiso,
recursos de IA como si fueran gameplay ni imágenes de otra franquicia.
Para noticias de plataforma, `juego` identifica la categoría editorial
(playstation, xbox o suscripciones) y las etiquetas identifican el juego o
la función concreta. Los tipos admitidos son captura_real, foto_real e
interfaz_real. Minecraft y Fortnite exigen captura_real.

## Validación

Ejecutar el workflow PF-127.1. El informe indica descargas reales distintas,
grupos de sujetos pendientes y candidatos encontrados. El generador exige
al menos tres imágenes diferentes y cobertura de todos los grupos definidos
en banco_multimedia_pf127.py; esta es una condición mínima, no una
certificación de calidad ni de derechos. Las versiones correctivas comparten
el banco del tema original. La generación se bloquea antes de TTS si falta
material. Las pruebas sin red no autorizan la publicación.

La asignación de playlists usa una credencial independiente
`YOUTUBE_PLAYLIST_OAUTH_JSON`; no se modifica el token de subida.
