# PF-125 — Banco de imágenes por juego y nuevas guías

Rama de preparación sin Actions. Mantiene el catálogo legado PF_IMAGENES_JSON. En el mismo Secret se pueden definir bancos `__bancos__` y asignaciones `__asignaciones__`, con identificadores de recursos concretos por tema. No publicar secretos, URLs firmadas ni pruebas privadas en Git.

Cada banco contiene `juego` y `recursos` (mapa por identificador). Cada recurso necesita los campos habituales (url, origen, credito, fuente_publica, derechos_confirmados) y además juego idéntico al del banco, uso_comercial=true, temas_autorizados (lista explícita), evidencia_permiso (referencia HTTPS de documentación del permiso) y, cuando proceda, vigente_hasta. Cada asignación contiene banco y recursos (lista de IDs). No se incorpora ninguna imagen nueva hasta comprobar efectivamente el permiso del titular; la ficha es una declaración editorial y no prueba legal automática. No reutilizar imágenes de GTA en otros juegos. No tocar el catálogo de historia.

Las cinco guías nuevas se apoyan en documentación oficial de Steam, Nintendo, PlayStation, Xbox y Minecraft y usan gráficos explicativos propios. El catálogo no contiene nuevos regalos de Epic ni altera el calendario semanal. Validación posterior: `python -m unittest -v test_pf125_banco test_pf125_temas test_pf124_banco test_pf122_recursos`. No ejecutada en esta rama.
