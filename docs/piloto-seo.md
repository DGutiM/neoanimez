# Piloto de guías públicas

Las 30 fichas iniciales son las de mayor `scored_by` (número de votos, no
nota media) del catálogo del 8 de diciembre de 2026; desempate por MAL ID.
Se mantienen los ID y slugs en `scripts/data/seo-piloto.json` para no retirar
enlaces publicados cuando cambien los votos. Los títulos y entradillas de esta
selección son editoriales, independientes de las traducciones automáticas.

`python3 scripts/generar_fichas_seo.py` actualiza HTML, directorio y sitemap
con el catálogo local. La sincronización mensual también lo ejecuta dentro del
candidato antes de publicar. No depende de APIs ni de cuentas de usuario.

Search Console: propiedad de dominio neoanimez.com o prefijo
https://www.neoanimez.com/. Enviar https://www.neoanimez.com/sitemap.xml y
revisar Indexación de páginas. En Rendimiento, filtrar por URLs que contengan
`/anime/` para ver consultas, impresiones y clics de las guías.
