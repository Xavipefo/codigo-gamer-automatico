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


## Importación de gameplay compartido (PF-132/133)

Ahora un vídeo propio o licenciado puede abastecer varios temas. Configura
`PF_CLIPS_JSON` con un objeto `_banco` (lista de fichas). Cada archivo debe
ser un MP4, MOV o WebM accesible mediante HTTPS directo, de 2 a 180 segundos y
hasta 120 MB. El runner extrae automáticamente los instantes indicados, los
comprueba como imágenes y puede emplear fragmentos sin audio original.
Los tiempos y etiquetas del ejemplo son ficticios: reemplazarlos por los
instantes y sujetos reales de una grabación autorizada.

```json
{
  "_banco": [
    {
      "url": "https://servidor-autorizado.example/deep-freeze.mp4",
      "derechos_confirmados": true,
      "origen": "propio",
      "credito": "Autor real",
      "fuente_publica": "https://www.minecraft.net/en-us/usage-guidelines",
      "licencia_url": "https://www.minecraft.net/en-us/usage-guidelines",
      "juego": "minecraft",
      "tipo_material": "captura_real",
      "temas": [
        "pf-nav26-minecraft-hielo",
        "pf-nav26-minecraft-guia-deep-freeze"
      ],
      "etiquetas": ["minecraft", "construccion"],
      "capturas": [
        {"segundo": 4, "etiquetas": ["hielo compacto"]},
        {"segundo": 12, "etiquetas": ["ladrillos de nieve"]},
        {"segundo": 20, "etiquetas": ["calcita"]}
      ]
    }
  ]
}
```

Las etiquetas generales de un clip deben describir el fragmento entero.
Las etiquetas de cada captura corresponden al fotograma exacto. Los ejemplos
no autorizan por sí mismos imágenes ni vídeos de terceros. También se puede
usar un banco compartido de fotografías en `PF_IMAGENES_JSON`, con una
lista `_banco` y la propiedad `temas` de cada ficha. No guardar claves,
URLs firmadas, grabaciones ni datos personales en el repositorio público.
Se admite un SHA-256 opcional para verificar el archivo original.

## Validación antes de recuperar vídeos

- PF-130: planos de hasta 4 s (Shorts) y 6 s (largos), sin regenerar la voz
  para cada cambio de imagen.
- PF-131: Gemini comprueba los sujetos del banco, los fotogramas centrales
  del MP4 y las portadas. Es una evaluación probabilística, no verifica
  jurídicamente los derechos ni sustituye la revisión humana.
- PF-132: los clips se verifican antes del montaje; solo se seleccionan si
  coincide una etiqueta concreta con la escena. Nunca se conserva su audio.
- PF-136: prueba técnica de descarga, clasificación y montaje con fotografías
  públicas, sin publicar ni producir una noticia real.
- Las portadas de juegos no GTA ya no se exportan como artefactos públicos.
  En un repositorio público, usar un almacenamiento privado para entregar
  futuras variantes A/B no públicas.

El flujo de recuperación debe comprobar el estado de cada vídeo original
en YouTube, conservarlo si ya está programado o publicado y crear una nueva
versión privada únicamente cuando el banco esté completo y auditado.
