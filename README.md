# TuHoy

Periódico digital en español en [tuhoy.com](https://tuhoy.com): noticias del mundo, inmigración y comunidad latina en EE. UU. Corre sobre **Ghost 6.69.0 + MySQL 8**, con un tema propio y una edición diaria automática que parte de fuentes reales.

La edición diaria automática la firma **Raul Garcia**. Los artículos enviados por el equipo conservan la autoría de su cuenta de Ghost.

## Índice

- [Arquitectura](#arquitectura)
- [Puesta en marcha](#puesta-en-marcha)
- [Variables de entorno](#variables-de-entorno)
- [Edición diaria](#edición-diaria)
- [Redacción (writer.py)](#redacción-writerpy)
- [Posts diarios en X](#posts-diarios-en-x-tuhoy_)
- [Página de Facebook](#página-de-facebook-tuhoy)
- [Instagram](#instagram-tuhoynoticias)
- [Canal de WhatsApp](#canal-de-whatsapp-tuhoy)
- [Boletín diario y crecimiento](#boletín-diario-y-crecimiento)
- [Scripts](#scripts)
- [Tema](#tema)
- [SEO y Google News](#seo-y-google-news)
- [Contacto del diario](#contacto-del-diario)
- [Correo](#correo)
- [Cloudflare](#cloudflare)
- [Copias de seguridad](#copias-de-seguridad)
- [Estructura del repo](#estructura-del-repo)

## Arquitectura

```
Lectores ──► Cloudflare (DNS, HTTPS, túnel) ──► Traefik (Coolify) ──► Ghost 6.69.0 :2368 ──► MySQL 8
                                                                          ▲
cron 06, 12 y 18 h Chicago ──► scripts/daily_edition.py ──► Admin API ────┘
                                     │
                                     ├─► scripts/writer.py ──► modelo de lenguaje (OpenAI u otro)
                                     └─► scripts/x_posts.py ──► un post en X por nota (@TuHoy_)
                                              ├─► scripts/facebook_posts.py ──► el mismo post en la página de Facebook TuHoy
                                              ├─► scripts/instagram_posts.py ──► foto + pie en @tuhoynoticias
                                              └─► scripts/tiktok_posts.py ──► foto + pie en TikTok @tuhoynoticias
cron 07 h Chicago ──► scripts/daily_digest.py ──► Ghost + Mailgun ──► boletín «Lo que importa hoy» a los suscriptores
cron 08 h Chicago ──► scripts/whatsapp_channel.py ──► correo con 1–2 notas para pegar en el canal de WhatsApp
cron cada hora    ──► scripts/indexnow.py ──► IndexNow (Bing, Yandex…) con las notas nuevas

Correo saliente:  Ghost ──► Brevo SMTP (info@tuhoy.com)
Correo entrante:  info@tuhoy.com ──► Cloudflare Email Routing ──► raulrgleon@gmail.com
```

- **Servidor:** el Dell de casa (192.168.1.100). Coolify gestiona el servicio **TuHoy Ghost** (panel en `http://192.168.1.100:8000`).
- **MySQL** no se publica a internet.
- **Admin:** https://tuhoy.com/ghost

## Puesta en marcha

En producción el stack lo despliega Coolify. El `docker-compose.yml` del repo es la referencia equivalente:

```bash
cp .env.example .env      # rellena contraseñas, claves y GHOST_URL
docker compose up -d
```

Ghost escucha en el puerto interno **2368**. No publiques 80/443 en el host si Traefik/Coolify ya los usan.

La primera visita a `/ghost` abre la pantalla de creación de cuenta; no hay credenciales de fábrica.

Para los scripts hace falta Python 3.10+ (solo biblioteca estándar) y una **integración personalizada** en Ghost → Settings → Integrations, cuya Admin API key va en `GHOST_ADMIN_API_KEY`.

## Variables de entorno

Todas viven en `.env` (permisos `600`, ignorado por git). Plantilla: [`.env.example`](.env.example).

| Variable | Uso |
| --- | --- |
| `MYSQL_*` | Base de datos de Ghost |
| `GHOST_URL` | URL pública (`https://tuhoy.com`) |
| `GHOST_ADMIN_API_KEY` | Clave `id:secret` de la integración, para los scripts |
| `MAIL_*` | SMTP de Brevo para Ghost (ver [Correo](#correo)) |
| `LLM_PROVIDER` | `openai`, `anthropic`, `gemini` u `openrouter` |
| `OPENAI_API_KEY` (u otra según proveedor) | Clave del modelo |
| `LLM_MODEL`, `LLM_BASE_URL` | Opcionales: modelo concreto y endpoint compatible con OpenAI |
| `LLM_FACTCHECK` | `1` (por defecto) activa la pasada de verificación de hechos |
| `X_*` | Posts de X (ver [Posts diarios en X](#posts-diarios-en-x-tuhoy_)) |
| `FB_MODE`, `FB_PAGE_ID`, `FB_PAGE_TOKEN` | Página de Facebook (ver [Página de Facebook](#página-de-facebook-tuhoy)) |
| `IG_MODE`, `IG_USER_ID` | Instagram @tuhoynoticias (ver [Instagram](#instagram-tuhoynoticias)); usa el token de la página |
| `TT_MODE`, `TT_CLIENT_KEY`, `TT_CLIENT_SECRET` | TikTok @tuhoynoticias (ver [TikTok](#tiktok-tuhoynoticias)) |
| `WA_MODE`, `WA_POSTS`, `WA_EMAIL_TO` | Canal de WhatsApp (ver [Canal de WhatsApp](#canal-de-whatsapp-tuhoy)) |
| `DIGEST_MODE`, `DIGEST_POSTS`, `DIGEST_MIN`, `DIGEST_NEWSLETTER` | Boletín diario (ver [Boletín diario](#boletín-diario-y-crecimiento)) |
| `INDEXNOW_KEY` | Clave pública de IndexNow, servida por el Worker `tuhoy-indexnow` |

En Coolify, las variables del contenedor se editan en TuHoy Ghost → Environment Variables.

## Edición diaria

[`scripts/daily_edition.py`](scripts/daily_edition.py) corre **tres veces al día: 06:00, 12:00 y 18:00 America/Chicago**, con unas 5 notas por edición (unas 15 al día):

| Ranura | Notas | Fuentes |
| --- | --- | --- |
| Inmigración (`--inmig`, 2) | Notas de inmigración y latinos en EE. UU. | La Opinión, El Diario NY, y las notas de inmigración de Univision, Telemundo y CNN en Español |
| General (`--general`, 2) | Mundo, política, economía, salud… | BBC Mundo, CNN en Español, Univision, Telemundo |
| Países (`--paises`, 1) | Llevan siempre la etiqueta **Venezuela** o **Cuba** (canales `/venezuela/` y `/cuba/`) | El Pitazo, Tal Cual, El Nacional (Venezuela); 14ymedio, CiberCuba (Cuba) |

Cómo trabaja cada edición:

1. Lee las fuentes: RSS o, para CNN en Español, Univision y Telemundo, su sitemap de Google News. El orden de las fuentes se sortea en cada edición y se intercalan, para que ninguna acapare la portada.
2. Descarta vídeos, directos, espectáculos y deportes, y las piezas de **más de 48 horas** (`MAX_AGE_HOURS`).
3. Descarta duplicados por URL, por título y por parecido con notas ya publicadas (estado en `data/edition_state.json`).
4. Extrae el texto de la fuente (quitando el menú que algunas páginas ponen antes del titular); si no hay texto útil o trae restos de código de la página, descarta la pieza. En la ranura de países exige poder leer el artículo completo. **No inventa noticias.**
5. Redacta la nota con `writer.py` (mínimo 200 palabras). Si la redacción falla o la fuente no da para desarrollar la noticia, **no publica** y pasa a la siguiente: ya no hay resúmenes extractivos de 3 a 5 frases.
6. Pone la foto de la fuente con su crédito; si la fuente no tiene o Ghost la rechaza, usa una foto libre de Wikimedia Commons. **Sin foto no publica**, porque Facebook y X mostrarían el logo del sitio en vez de la imagen de la noticia. Univision sirve sus fotos en AVIF, que Ghost 6 rechaza (415): se convierten a JPEG con Pillow, instalado para el usuario en `~/.local` porque el servidor no tiene pip (sin Pillow, esas fotos se descartan y se pasa a Commons). Añade etiquetas (sección + Venezuela/Cuba si el titular o la entradilla los nombran), extracto y meta SEO.
7. Publica en Ghost **sin destacar**: la portada la decide el equipo (ver «Portada»). Si el verificador encontró afirmaciones sin respaldo en la fuente (ya eliminadas del texto), la nota se publica igual con la etiqueta interna `#revisar` y se anota en `data/review_queue.jsonl`. Que la nota sea breve o tenga una sola fuente ya no la marca.

Fuentes descartadas: **France 24**, **EFE** y **AP** bloquean la lectura automática (403); **Voz de América** no publica desde marzo de 2025; Cubanet y Diario de Cuba no dejan leer el texto. Google News no sirve porque cifra los enlaces.

```bash
python3 scripts/daily_edition.py --dry-run            # muestra qué publicaría, sin redactar ni publicar
python3 scripts/daily_edition.py --inmig 2 --general 2 --paises 1   # una edición a mano
```

Instalar o reinstalar el cron (edición, posts de X, Facebook, Instagram y TikTok, correo del canal de WhatsApp, boletín, IndexNow y plantillas de Ghost):

```bash
bash scripts/install_daily_cron.sh
```

El servidor está en UTC: el cron se lanza cada hora en punto y solo sigue si en Chicago son las 06, 12 o 18 (cubre horario de verano e invierno). Justo después de cada edición corre `x_posts.py`.

Logs: `logs/daily.log` (actividad) y `logs/daily-errors.log` (errores).

## Redacción (writer.py)

[`scripts/writer.py`](scripts/writer.py) hace tres pasadas con el modelo:

1. **Borrador** ([`prompts/draft.md`](prompts/draft.md)) a partir del texto de la fuente.
2. **Edición** ([`prompts/edit.md`](prompts/edit.md)) para estilo y claridad.
3. **Verificación de hechos** ([`prompts/factcheck.md`](prompts/factcheck.md)): compara cada dato con la fuente y marca lo que no cuadra.

La voz del periódico y las frases prohibidas están en [`prompts/voice.md`](prompts/voice.md); hay ejemplos de mala versión, buena versión y nota en [`prompts/examples/`](prompts/examples/).

Evaluar cambios en los prompts con 5 historias guardadas:

```bash
python3 scripts/eval_writer.py --build   # guarda 5 historias reales en data/eval_stories/
python3 scripts/eval_writer.py           # compara y escribe data/eval_report.md
```

## Posts diarios en X (@tuhoy_)

[`scripts/x_posts.py`](scripts/x_posts.py) corre **justo después de cada edición** (06:00, 12:00 y 18:00 America/Chicago): **cada nota nueva sale con su post**.

1. Toma las notas publicadas en las últimas 30 horas que aún no tienen post (historial en `data/x_queue.json`), sin `#resumen-automatico` (las `#revisar` también salen). Entran también las que sube el equipo a mano o por correo.
2. Escribe un post por nota con [`prompts/tweets.md`](prompts/tweets.md), ordenados de más a menos importante (máximo `X_POSTS` por tanda; hoy 14).
3. Los reparte cada `X_SPACING` minutos (60) desde unos minutos después de la edición hasta la siguiente (la última tanda, hasta las 23:00). Si hay más notas que huecos, los junta (mínimo 20 minutos). Los posts pendientes de tandas anteriores se conservan y los nuevos van detrás.
4. `X_LINKS=2` es un cupo **por día**: los 2 primeros posts del día llevan enlace (cuestan $0.20); el resto, no.
5. Lo entrega según `X_MODE`:
   - `email` (gratis): manda un correo a `X_EMAIL_TO` con los posts y un botón **Publicar en X** que abre X con el texto y el enlace listos.
   - `api`: los publica solos en @tuhoy_. Un cron cada 15 minutos (`--post-due`) publica los que ya tocan.

La API de X es de pago por uso desde 2026 (unos $0.015 por post sin enlace y $0.20 con enlace). Para activar el modo `api`: comprar créditos en [console.x.com](https://console.x.com) con la cuenta @tuhoy_, crear una app con permisos de lectura y escritura, poner las cuatro claves `X_*` en `.env` y cambiar `X_MODE=api`. `X_LINKS` decide cuántos posts llevan enlace (los más importantes primero).

**Estado actual:** `X_MODE=api`, publicando solo en @TuHoy_ con la app `TuHoy_` (id 33505696) de console.x.com. Si un post lleva más de 2 horas de retraso (por ejemplo, el servidor estuvo apagado) se marca como vencido y no se publica, para no soltar varios de golpe.

**Estrategia (presupuesto $20/mes):** un post por nota (unos 15 al día con las tres ediciones), 2 al día con enlace (`X_LINKS=2`): unos $0.60 al día, ~$18 al mes. Si se queda corto, bajar `X_POSTS` o pasar a `X_LINKS=1`.

```bash
python3 scripts/x_posts.py --dry-run   # muestra los posts de las notas nuevas, sin tocar la cola
python3 scripts/x_posts.py             # los escribe y los envía (o encola)
```

Logs: `logs/daily.log` (líneas `[x]`) y `logs/x-errors.log`.

**Perfil de @TuHoy_:** nombre "TuHoy", foto [`brand/x-avatar.jpg`](brand/x-avatar.jpg) (icono TH), portada [`brand/x-banner.jpg`](brand/x-banner.jpg) (1500×500), bio "Noticias en español, claras y verificadas: inmigración, latinos en EE. UU., política y el mundo. Todos los días. 📰", ubicación Estados Unidos y web https://tuhoy.com. Es cuenta profesional (tipo Business, categoría "Media & News Company"). Tiene fijado un post de bienvenida ([2107338626678067255](https://x.com/TuHoy_/status/2107338626678067255)).

## Página de Facebook (TuHoy)

[`scripts/facebook_posts.py`](scripts/facebook_posts.py) publica en la [página TuHoy](https://www.facebook.com/tuhoynoticias) (ID `1408807572318535`) **los mismos posts que X, a la misma hora**, con el enlace a la nota: Facebook arma la vista previa con la foto y el titular. No llama al modelo ni escribe textos propios: lee `data/x_queue.json` (solo lectura) y apunta lo publicado en `data/fb_queue.json`.

- Corre cada 15 minutos desde el cron y solo actúa si `FB_MODE=api`.
- Para no dar sobresaltos publica como mucho **un post por pasada** y nunca los que llevan más de 2 horas de retraso.
- Publicar en una página propia con la Graph API es gratis.

Configuración (ya hecha):

1. Página "TuHoy", categoría "Sitio web de noticias y medios de comunicación", web https://tuhoy.com, teléfono +1 402 824 0388 y correo info@tuhoy.com. La administra el perfil de Raul Garcia.
2. App de Meta **TuHoy Publicador** (App ID `1625626036013171`, caso de uso "Administrar todo en tu página", sin portafolio comercial), con permisos `pages_show_list`, `pages_read_engagement` y `pages_manage_posts`, autorizada **solo para la página TuHoy**.
3. Token de usuario generado en el [Explorador de la Graph API](https://developers.facebook.com/tools/explorer/) y ampliado a larga duración en el [depurador de tokens](https://developers.facebook.com/tools/debug/accesstoken/). Con él, `GET /me/accounts` da el **token de página, que no caduca**. Ese token va en `FB_PAGE_TOKEN` (solo en `.env`).

Si el token deja de valer (por ejemplo, si Raul cambia la contraseña de Facebook o quita la app), se repite el paso 3.

La vista previa sale de las etiquetas `og:` de la nota. El tema declara `og:locale` = `es_LA` porque Facebook rechaza la página entera con `es_US`, que no está en su lista de idiomas. Si cambias la foto de una nota ya compartida, pide a Facebook que la vuelva a leer:

```bash
curl -X POST https://graph.facebook.com/v23.0/ -d "id=https://tuhoy.com/<slug>/" -d scrape=true -d "access_token=$FB_PAGE_TOKEN"
```

```bash
python3 scripts/facebook_posts.py --dry-run   # muestra lo que publicaría ahora
python3 scripts/facebook_posts.py             # publica lo que toca
```

Logs: `logs/facebook.log` y `logs/facebook-errors.log`.

## Instagram (@tuhoynoticias)

Cuenta profesional de negocio, categoría «News & media website», bio «Las noticias que importan, en español.» con tuhoy.com. No es @raul_garcia_us ni @rgcar.run.

[`scripts/instagram_posts.py`](scripts/instagram_posts.py) publica **los mismos posts que X, a la misma hora**: Instagram no arma vista previa con enlace, así que sube la foto de la nota y pone el texto + la URL en el pie. Lee `data/x_queue.json` (solo lectura) y apunta lo publicado en `data/ig_queue.json`.

- Corre cada 15 minutos desde el cron y **solo actúa si `IG_MODE=api`**. En producción está en `api` (Raul lo activó el 13-oct-2026).
- Mismas reglas que Facebook: como mucho **un post por pasada** y ninguno con más de 2 horas de retraso. Sin foto, se omite.
- @tuhoynoticias está ligada 1:1 a la página de Facebook TuHoy (`IG_USER_ID=17841472487834968`). El token de página incluye `instagram_basic` e `instagram_content_publish`. Primero publicado: https://www.instagram.com/p/Decj_SNjrUU/

```bash
python3 scripts/instagram_posts.py --dry-run   # muestra lo que publicaría ahora
python3 scripts/instagram_posts.py             # publica lo que toca
```

Logs: `logs/instagram.log` y `logs/instagram-errors.log`.

## TikTok (@tuhoynoticias)

Cuenta [tiktok.com/@tuhoynoticias](https://www.tiktok.com/@tuhoynoticias). Bio «Las noticias que importan, en español.» No es el TikTok personal.

[`scripts/tiktok_posts.py`](scripts/tiktok_posts.py) publica **los mismos posts que X, a la misma hora**: TikTok no arma vista previa con enlace, así que sube la foto de la nota (modo foto) y pone el texto + la URL en la descripción. Lee `data/x_queue.json` (solo lectura) y apunta lo publicado en `data/tt_queue.json`.

- Corre cada 15 minutos desde el cron y **solo actúa si `TT_MODE=api`** (encendido desde el 14-oct-2026, app sandbox TuHoy).
- Mismas reglas que Instagram: como mucho **un post por pasada** y ninguno con más de 2 horas de retraso. Sin foto, se omite. Si hay 15 notas, salen 15 posts, uno cada 15 minutos, en la hora que ya marcó X.
- TikTok exige una app en [developers.tiktok.com](https://developers.tiktok.com/) (Content Posting API, Direct Post, ámbitos `video.upload` / `video.publish`) y verificar que el dominio `tuhoy.com` es nuestro, para que puedan leer las fotos. Autorizar @tuhoynoticias: `python3 scripts/tiktok_oauth.py`. Tokens en `data/tt_auth.json` (gitignore).
- Hasta que TikTok **audite** la app de Production, la API solo deja publicar en **privado** (cuenta también en privado). El script lo intenta público y, si TikTok bloquea, lo deja privado y lo anota en el log. Las fotos PNG se convierten a JPEG: TikTok no acepta PNG al tirar de URL.

```bash
python3 scripts/tiktok_posts.py --dry-run   # muestra lo que publicaría ahora
python3 scripts/tiktok_posts.py             # publica lo que toca
python3 scripts/test_tiktok_posts.py
```

Logs: `logs/tiktok.log` y `logs/tiktok-errors.log`.

## Canal de WhatsApp (TuHoy)

Canal [whatsapp.com/channel/0029Vb9BtwBA89MgSh7P3a45](https://www.whatsapp.com/channel/0029Vb9BtwBA89MgSh7P3a45). Es un boletín de un sentido, no un chat. El WhatsApp de avisos sigue en [wa.me/14028240388](https://wa.me/14028240388).

**Meta no tiene API oficial para publicar en canales.** No se puede hacer lo mismo que con X, Facebook, Instagram o TikTok. Las pasarelas no oficiales (sesión del teléfono) pueden bloquear el número de avisos; TuHoy no las usa.

[`scripts/whatsapp_channel.py`](scripts/whatsapp_channel.py) envía **un correo al día** (08:00 Chicago, `WA_MODE=email`) con las **2 primeras notas** de la mañana, foto, texto y enlace listos para pegar en el canal. Un envío por día (`data/wa_queue.json`).

```bash
python3 scripts/whatsapp_channel.py --dry-run
python3 scripts/whatsapp_channel.py
python3 scripts/test_whatsapp_channel.py
```

Logs: `logs/whatsapp-channel.log`.

## Boletín diario y crecimiento

Punto de partida (13-oct-2026): 2 suscriptores, página de Facebook recién creada y entre 10 y 50 visitas reales al día según Cloudflare Web Analytics. Las cifras de «visitantes» del panel de tráfico de Cloudflare (~550/día) incluyen sobre todo robots.

**Boletín «Lo que importa hoy».** [`scripts/daily_digest.py`](scripts/daily_digest.py) sale a las **07:00 Chicago**, después de la edición de las 06:00. Crea en Ghost un post de **solo correo**: no aparece en la web y lleva la etiqueta interna `#boletin`. Ghost lo envía con Mailgun (`mg.tuhoy.com`) a todos los suscriptores de la newsletter `default-newsletter`.

- Elige hasta `DIGEST_POSTS` notas (6) de las últimas 24 horas, con foto y sin `#resumen-automatico`. Las secciones se turnan, empezando por Inmigración, con un máximo de 3 por sección.
- Solo la primera nota lleva foto; las demás, titular, entradilla y enlace. Al final pide suscribirse y seguir en Facebook, Instagram, TikTok, X y el [canal de WhatsApp](https://www.whatsapp.com/channel/0029Vb9BtwBA89MgSh7P3a45).
- Un boletín por día como máximo (`data/digest_state.json`), y ninguno si hay menos de `DIGEST_MIN` notas (3). Solo actúa con `DIGEST_MODE=on`.
- Las integraciones de Ghost no pueden enviar vistas previas, así que `--test` hace un envío real filtrado por la etiqueta de miembro `prueba-boletin`, que solo lleva el correo indicado.

```bash
python3 scripts/daily_digest.py --dry-run                  # notas elegidas y HTML, sin crear nada
python3 scripts/daily_digest.py --test raulrgleon@gmail.com # prueba solo a ese suscriptor
```

**Captación en la web (tema 1.5.4).** Cada nota tiene botones para compartir por WhatsApp, Facebook y X (además de «Compartir» y «Copiar enlace»). Al final de la nota hay una caja de suscripción «Lo que importa hoy, en tu correo», que no ven los ya suscritos, y enlaces a Facebook (`facebook.com/tuhoynoticias`), Instagram, [TikTok](https://www.tiktok.com/@tuhoynoticias), X y el [canal de WhatsApp](https://www.whatsapp.com/channel/0029Vb9BtwBA89MgSh7P3a45). El pie enlaza también esas redes.

**Buscadores.** [`scripts/indexnow.py`](scripts/indexnow.py) avisa cada hora por IndexNow (Bing, que alimenta a DuckDuckGo, Yahoo y ChatGPT, además de Yandex, Seznam y Naver) de las notas publicadas que aún no se avisaron (`data/indexnow_state.json`). La clave se sirve en `https://tuhoy.com/<INDEXNOW_KEY>.txt` desde el Worker de Cloudflare `tuhoy-indexnow`, en la ruta `tuhoy.com/<clave>.txt`. Google no usa IndexNow: lee los sitemaps enviados en Search Console. Google News ya no admite altas manuales en Publisher Center; incluye los sitios de forma automática según su contenido.

Logs: `logs/digest.log` y `logs/indexnow.log`.

## Scripts

| Script | Qué hace |
| --- | --- |
| [`daily_edition.py`](scripts/daily_edition.py) | Una edición (cron 6, 12 y 18 h; ver arriba) |
| [`writer.py`](scripts/writer.py) | Cliente del modelo y las tres pasadas de redacción |
| [`eval_writer.py`](scripts/eval_writer.py) | Compara redacción extractiva vs. modelo |
| [`rewrite_published.py`](scripts/rewrite_published.py) | Reescribe notas ya publicadas desde su fuente; conserva URL, fecha e imagen y guarda copia (`--restore` para deshacer) |
| [`seo_repair.py`](scripts/seo_repair.py) | Repara texto residual, descripciones, títulos SEO e indexación |
| [`use_source_photos.py`](scripts/use_source_photos.py) | Pone la foto de la fuente y su crédito en cada nota. `--sin-foto` (con `--dry-run` opcional) solo rellena las notas publicadas sin portada: foto de la fuente o, si no hay, de Commons |
| [`fix_story_images.py`](scripts/fix_story_images.py) | Sustituye fotos genéricas por imágenes de Wikimedia Commons |
| [`legal_pages.py`](scripts/legal_pages.py) | Crea/actualiza Contacto, Privacidad y Términos (`--only contacto` para tocar una sola; el teléfono está en `PHONE`) |
| [`upload_theme.py`](scripts/upload_theme.py) | Empaqueta, sube y activa el tema `themes/tuhoy` |
| [`upload_routes.py`](scripts/upload_routes.py) | Sube `routes.yaml` a Ghost con copia previa de las rutas activas |
| [`seed_inmigracion.py`](scripts/seed_inmigracion.py) | Primera tanda de notas de Inmigración (histórico) |
| [`x_posts.py`](scripts/x_posts.py) | Escribe y programa un post de X por cada nota nueva tras cada edición |
| [`facebook_posts.py`](scripts/facebook_posts.py) | Publica los mismos posts en la página de Facebook TuHoy a su hora |
| [`instagram_posts.py`](scripts/instagram_posts.py) | Publica los mismos posts en @tuhoynoticias (foto + pie; `IG_MODE=api`) |
| [`tiktok_posts.py`](scripts/tiktok_posts.py) | Publica los mismos posts en TikTok @tuhoynoticias (foto + pie; `TT_MODE=api`) |
| [`tiktok_oauth.py`](scripts/tiktok_oauth.py) | Autoriza @tuhoynoticias y guarda el token |
| [`whatsapp_channel.py`](scripts/whatsapp_channel.py) | Correo diario con 1–2 notas para pegar en el canal de WhatsApp (`WA_MODE=email`) |
| [`daily_digest.py`](scripts/daily_digest.py) | Envía el boletín diario «Lo que importa hoy» a las 07:00 Chicago |
| [`indexnow.py`](scripts/indexnow.py) | Avisa a Bing y otros buscadores (IndexNow) de las notas nuevas, cada hora |
| [`apply_ghost_overrides.sh`](scripts/apply_ghost_overrides.sh) | Copia las plantillas de correo propias (`ghost-overrides/`) dentro del contenedor de Ghost y traduce el asunto de la invitación |
| [`install_daily_cron.sh`](scripts/install_daily_cron.sh) | Instala el cron de la edición diaria, los posts de X, Facebook, Instagram y TikTok, el correo del canal de WhatsApp, el boletín, IndexNow y las plantillas de correo |

Todos leen `.env` y usan la Admin API con un User-Agent de navegador (Cloudflare bloquea con error 1010 los User-Agent de script).

## Tema

El tema propio está en [`themes/tuhoy/`](themes/tuhoy/) (versión en `package.json`; súbela en cada cambio). Para publicarlo:

```bash
python3 scripts/upload_theme.py   # empaqueta, sube y activa el tema
```

También se puede subir el ZIP a mano en Ghost → Settings → Design → Change theme → Upload theme.

Incluye la plantilla `sitemap-news.hbs` para Google News, el pie con enlaces legales, a Facebook, Instagram y TikTok @tuhoynoticias, @TuHoy_ en X, al [canal de WhatsApp](https://www.whatsapp.com/channel/0029Vb9BtwBA89MgSh7P3a45) y al WhatsApp/teléfono de avisos, el recuadro «¿Sabes algo que debamos contar?» con botón de WhatsApp al final de cada nota, botones para compartir y caja de suscripción (ver [Boletín diario y crecimiento](#boletín-diario-y-crecimiento)), la meta `twitter:site` y la meta de verificación de Search Console.

### Portada

- **Última hora:** franja con las 8 notas más recientes.
- **Apertura:** la noticia grande y las 3 de al lado son las **4 notas destacadas modificadas más recientemente** (`order="updated_at desc"` en `home.hbs`). Para poner una nota en portada: abre la nota → Settings → **Feature this post** → Update. Pasa a ser la principal al momento, aunque la noticia sea de días atrás. Para quitarla, desmárcala. Editar una nota destacada también la sube.
- Las ediciones automáticas **no destacan nada**: la apertura solo cambia cuando el equipo destaca o edita una nota.
- **Secciones** (Política, Mundo, Economía…): las 5 más recientes de cada una, sin las destacadas para no repetirlas.

**Hook de temas:** Ghost 5 descarga los ZIP de GitHub con permisos 000 y helpers de Ghost 6, lo que rompe la instalación en Docker. El compose carga [`ghost-hooks/sanitize-github-theme.js`](ghost-hooks/sanitize-github-theme.js) para arreglarlo. No borres ese archivo y reinicia TuHoy Ghost en Coolify si lo cambias.

## SEO y Google News

- **Rutas:** [`routes.yaml`](routes.yaml) publica `/noticias-google/` con la plantilla `sitemap-news` (XML). En Ghost 6 un path `*.xml` lo come el middleware de archivos estáticos y responde `File not found` antes de las rutas; por eso no usamos `/news-sitemap.xml/`. Cloudflare redirige esa URL antigua a `/noticias-google/`.
- **Subir rutas:** `python3 scripts/upload_routes.py`. Si Ghost responde 403/501 con la clave de integración, copiar `routes.yaml` a `content/settings/routes.yaml` del volumen y reiniciar Ghost.
- **Sitemaps:** `https://tuhoy.com/sitemap.xml` (de Ghost) y `https://tuhoy.com/noticias-google/` (las 100 notas más recientes, sin `#resumen-automatico`).
- **Search Console:** propiedad de prefijo de URL `https://tuhoy.com/`, verificada con meta tag en el tema. Enviar el sitemap `https://tuhoy.com/noticias-google/`.

## Contacto del diario

- Correo: info@tuhoy.com (reenvía a Gmail, ver abajo).
- Teléfono y WhatsApp de avisos: **(402) 824-0388** (`https://wa.me/14028240388`, `tel:+14028240388`). Aparece en el pie, al final de cada nota y en `/contacto/`. Si cambia, edita `themes/tuhoy/partials/footer.hbs`, `themes/tuhoy/post.hbs` y `PHONE`/`PHONE_WA` en `scripts/legal_pages.py`.
- Canal de WhatsApp (noticias, no es un chat): [whatsapp.com/channel/0029Vb9BtwBA89MgSh7P3a45](https://www.whatsapp.com/channel/0029Vb9BtwBA89MgSh7P3a45). En el pie, al final de cada nota, `/contacto/` y el boletín.
- Instagram: [@tuhoynoticias](https://www.instagram.com/tuhoynoticias/). En el pie y al final de cada nota.
- TikTok: [@tuhoynoticias](https://www.tiktok.com/@tuhoynoticias). En el pie, al final de cada nota y el boletín. Publicación automática: [`tiktok_posts.py`](scripts/tiktok_posts.py) (misma cola que X).

## Correo

**Saliente (Ghost → lectores):** Brevo SMTP (plan gratis, 300 correos/día).

- Host `smtp-relay.brevo.com`, puerto `587`, `secure=false`.
- Remitente `TuHoy <info@tuhoy.com>` (`mail__from`).
- En Ghost → Settings → Membership, la dirección de soporte (`members_support_address`) es `info@tuhoy.com`; así los magic links salen de info@ y no de noreply@.
- Dominio autenticado en Brevo: registros `brevo-code`, DKIM `brevo1/brevo2._domainkey` y DMARC en Cloudflare.
- Logs de envío: Brevo → Transactional → Logs.
- Brevo desactiva las claves SMTP tras 90 días sin uso.

**Entrante (info@tuhoy.com):** Cloudflare Email Routing reenvía `info@tuhoy.com` → `raulrgleon@gmail.com`. El resto de direcciones se descartan (catch-all: Drop). El registro de actividad está en Cloudflare → Email Routing → Activity log.

El reenvío de Namecheap no sirve porque el dominio usa los nameservers de Cloudflare.

**Invitación al equipo (staff) en español:** Ghost no deja editar este correo desde el panel. La versión propia está en [`ghost-overrides/mail/invite-user.html`](ghost-overrides/mail/invite-user.html) (título "¡Bienvenido!", botón "Activar mi cuenta", icono de TuHoy y ayuda en info@tuhoy.com). [`scripts/apply_ghost_overrides.sh`](scripts/apply_ghost_overrides.sh) la copia sobre `invite-user.html` e `invite-user-by-api-key.html` de Ghost (`core/server/lib/mail/templates/` en Ghost 6; `core/server/services/mail/templates/` en Ghost 5) entrando al contenedor por `/proc/<pid>/root` (Ghost corre con el mismo usuario, uid 1000). Ghost lee la plantilla en cada envío, así que no hace falta reiniciar. El cron la vuelve a aplicar cada 10 minutos porque Coolify recrea el contenedor en cada despliegue (registro en `logs/overrides.log`). El asunto es "Te invitamos a unirte a TuHoy": el mismo script parchea `core/server/services/invites/invites.js` (`Invites.js` en Ghost 5) y, como Ghost solo lo lee al arrancar, lo reinicia con SIGTERM (Docker lo levanta en unos segundos por `restart: unless-stopped`; el script espera a que tuhoy.com responda 200). Solo reinicia cuando el parche falta, es decir, una vez tras cada despliegue. Si Ghost se actualiza, revisa que las variables de la plantilla (`{{resetLink}}`, `{{ siteUrl }}`, `{{recipientEmail}}`) sigan existiendo.

**SPF:** `v=spf1 include:_spf.mx.cloudflare.net include:spf.brevo.com ~all`. Debe haber un solo registro SPF; si añades otro proveedor, agrégalo a este.

## Cloudflare

- DNS, HTTPS y túnel (`DNET-HOME`) para `tuhoy.com`.
- El origen recibe HTTP. Si Ghost (`url=https://tuhoy.com`) no sabe que la petición original era HTTPS, redirige en bucle (`ERR_TOO_MANY_REDIRECTS`). Las etiquetas Traefik del compose mandan `X-Forwarded-Proto: https`. Deja apagado el redirect HTTP→HTTPS de Coolify.
- Registros MX: `route1/2/3.mx.cloudflare.net` (los gestiona Email Routing; no los edites a mano).
- **Web Analytics** (sitio `c754ddb163c14a26b2a9a6294ef09087`, instalación automática): mide las visitas reales, sin robots. Panel en Cloudflare → Analytics & Logs → Web Analytics.
- **Worker `tuhoy-indexnow`:** solo responde la clave de IndexNow en `tuhoy.com/<clave>.txt`; no toca el resto del sitio.

## Copias de seguridad

1. Volumen de contenido de Ghost (`/var/lib/ghost/content`): imágenes, temas, ajustes.
2. Volumen o dump de MySQL (`/var/lib/mysql`).

En Coolify: TuHoy Ghost → Backups. Los scripts que modifican notas guardan además su propia copia en `data/backup-posts-*.json` (ignorada por git).

## Estructura del repo

```
docker-compose.yml   Stack de referencia (Ghost + MySQL + correo)
.env.example         Plantilla de variables
routes.yaml          Rutas de Ghost (sitemap de noticias)
ghost-hooks/         Parche para instalar temas de GitHub en Ghost 5
ghost-overrides/     Plantillas de correo propias que sustituyen a las de Ghost
themes/tuhoy/        Tema propio
scripts/             Edición diaria, redacción y mantenimiento
prompts/             Voz, ejemplos y prompts del redactor
brand/               Logo, icono e imágenes del perfil de X
data/                Estado y fixtures (lo sensible está en .gitignore)
public/, Dockerfile, nginx.conf   Portada estática anterior; ya no es el origen de tuhoy.com
```


## Artículos por correo y permisos del equipo

`articulos@tuhoy.com` e `info@tuhoy.com` reenvían a la cuenta Gmail de Raul mediante Cloudflare Email Routing. No se requieren cuentas Google Workspace. `info@` sigue siendo contacto general; solo `articulos@` activa la recepción editorial.

1. Invita en Ghost → Ajustes → Equipo, eligiendo el rol nativo. La invitación muestra el rol asignado y las instrucciones de correo.
2. La persona acepta y activa su cuenta. Invitaciones pendientes, cuentas desactivadas, direcciones desconocidas y roles no reconocidos no pueden publicar.
3. Desde el mismo correo de su cuenta, envía a `articulos@tuhoy.com`: título en asunto, texto en cuerpo. Hasta 5 imágenes JPG/PNG/WebP de 3 MB cada una y 10 MB por mensaje. No se admiten Word/PDF ni otros adjuntos. HTML se convierte a texto seguro; no se conservan estilos ni se descargan imágenes remotas. Usa correos nuevos, sin conversaciones anteriores ni firmas innecesarias.
4. Recibe un código de confirmación para ese artículo. Envía un **nuevo** mensaje a `articulos@tuhoy.com` con asunto exacto `CONFIRMAR código`. Vence en 48 h. No publica solamente por reconocer el campo From: la confirmación demuestra acceso al buzón de la cuenta autorizada.
5. Contributor/Colaborador: borrador privado y aviso a Raul; Author/Autor, Editor, Administrator y Owner: publicación web después de confirmar. No envía newsletters a suscriptores. Las respuestas informan del resultado. Los roles se vuelven a consultar antes de publicar; no se toman permisos del texto del correo ni de una configuración paralela.

Servicio aislado Python estándar `scripts/email_articles.py`, ejecutado cada minuto por `deploy/tuhoy-email-articles.timer`. Lee Gmail mediante IMAP TLS en modo readonly y BODY.PEEK: no marca leído, mueve ni elimina correo. Envía confirmaciones usando Brevo desde `info@tuhoy.com`, Reply-To `articulos@`. No usa IA, no consume tokens y no reescribe el contenido. Los mensajes antiguos quedan fuera mediante una línea base de UID al activar el servicio.

Estado privado SQLite: `data/mail-private/intake.sqlite`, directorio 700, umask 077. Guarda pendientes, outbox, UIDVALIDITY y deduplicación por remitente/Message-ID. Publicación recuperable por slug determinista: siempre crea borrador primero, reconcilia si hay un fallo y evita repetir publicaciones. Los pendientes expirados y artículos terminados eliminan sus cuerpos/adjuntos del estado. Máximo cinco artículos pendientes de confirmación por remitente; los adicionales no se procesan hasta confirmar o expirar los anteriores. Los avisos pueden repetirse si se interrumpe el proceso exactamente después del envío SMTP y antes de guardar el acuse; los artículos no se vuelven a publicar. Una modificación del UIDVALIDITY bloquea el procesamiento hasta reconciliar manualmente. Errores de red se reintentan en el próximo ciclo; consultar `journalctl -u tuhoy-email-articles.service`.

Instalación (configurar secretos antes, sin valores reales en este README):

```sh
sudo install -m 600 /ruta/configuracion-segura /etc/tuhoy-mail.env
mkdir -p data/mail-private && chmod 700 data/mail-private
sudo install -m 644 deploy/tuhoy-email-articles.* /etc/systemd/system/
sudo systemctl daemon-reload
# Inicializar una sola vez con las variables de /etc/tuhoy-mail.env:
sudo systemd-run --wait --pipe --collect --uid=raul -p EnvironmentFile=/etc/tuhoy-mail.env -p UMask=0077 /usr/bin/python3 /home/raul/tuhoy/scripts/email_articles.py --initialize
sudo systemctl enable --now tuhoy-email-articles.timer
```

Las credenciales de Gmail son independientes del estado de Ghost; rotar una contraseña requiere actualizar `/etc/tuhoy-mail.env`. El servicio se ejecuta como Raul, con filesystem readonly salvo su estado y límites de recursos. No exponer este archivo ni el SQLite en GitHub o en la web. Incluir ambos en respaldos **cifrados**: para SQLite usar su API de backup o `.backup` con sqlite3. No copiar una base abierta de forma insegura. Respaldo inicial consistente y cifrado: /data/tuhoy/backups/email-intake-20261009T020723Z.tar.gz.enc (AES-256-CBC/PBKDF2; clave protegida compartida del respaldo del servidor). La periodicidad de estos respaldos sigue pendiente; no existe almacenamiento externo nuevo.

Invitaciones: `scripts/patch_invite_permissions.py` añade únicamente información del rol al mail en Ghost 5 y 6 (`Invites.js` en Ghost 5, `invites.js` en Ghost 6); no modifica ACL. `apply_ghost_overrides.sh` aplica plantilla y parche tras un despliegue de Coolify, valida sintaxis, conserva el código previo y reinicia Ghost solo si falta el parche. Una versión incompatible aborta sin modificar el código. Desactivar recepción: `sudo systemctl disable --now tuhoy-email-articles.timer`; terminar una ejecución en curso solo después de revisar su estado. No elimina artículos, correos ni reglas de reenvío.

Pruebas:

```sh
python3 -m unittest discover -s scripts -p test_email_articles.py -v
# Sobre una copia del Invites.js parcheado, sin enviar invitaciones reales:
node scripts/test_invite_permissions.cjs /ruta/Invites.js
```

Verifican roles, cambio de permisos, cuentas inactivas, confirmación/expiración, suplantación, duplicados, recuperación tras publicación, HTML seguro, tipos de adjuntos y ambas variantes de invitación para los cuatro roles invitables. Nunca ejecutarlas enviando artículos ficticios para publicar en producción.

## Navegación del tema (1.4.8)

El menú principal y el menú móvil usan la **navegación primaria de Ghost** (`{{navigation}}`). Para añadir, quitar, ordenar o cambiar enlaces: Ajustes → Navigation → Primary navigation → Guardar. No hay que editar ni volver a desplegar el tema. Las etiquetas y URLs se renderizan con el helper nativo de Ghost, que conserva el enlace activo y el estilo existente. La navegación secundaria y el pie mantienen su configuración anterior.

Un enlace no crea una página ni una sección en la portada: el destino debe existir. Las secciones editoriales de la portada se configuran aparte en `home.hbs`. Despliegue: `python3 scripts/upload_theme.py`, sin reiniciar Ghost ni cambiar artículos, miembros o configuraciones de Navigation.

## Secciones Venezuela y Cuba

`/venezuela/` y `/cuba/` son canales paginados de Ghost, usando el diseño de sección y sus etiquetas públicas. No cambian las URLs de artículos ni los quitan de portada/Mundo. Para incluir una noticia, añade **Venezuela** o **Cuba** a sus etiquetas conservando la etiqueta principal; un artículo puede aparecer en ambas. Las etiquetas y metadatos se gestionan en Ghost. Publicar rutas: `python3 scripts/upload_routes.py` (respalda las rutas activas antes de subirlas).

La incorporación inicial de noticias publicadas con referencia explícita al país en el título se registra con respaldo de etiquetas previas en `/data/tuhoy/backups/country-sections-20261009/`. No se publican borradores ni se modifican textos, autores o fechas de publicación. Las noticias futuras se incluyen al asignar su etiqueta; guardar un enlace en Navigation no crea una sección automáticamente.

En esta instalación Ghost5 la carga de rutas por clave de integración devuelve501. Se respaldó el archivo activo, se copió `routes.yaml` al volumen persistente `content/settings/routes.yaml` y se reinició únicamente Ghost (arranque3s). Ambas secciones tienen título/canonical propios y tres noticias iniciales; portada y sitemap200. Respaldo privado de rutas y etiquetas previas: `/data/tuhoy/backups/country-sections-20261009/`. Las taxonomías de esas etiquetas redirigen al canal canónico.

## Explore en Ghost5

**Ghost 6 (desde el 12-oct-2026):** el botón Explore ya es un enlace normal a una pestaña nueva; `apply_ghost_overrides.sh` solo aplica este parche si encuentra el código de Ghost 5.

El directorio actual Explore bloquea su apertura en iframe. `scripts/patch_explore_link.py` cambia únicamente el botón Explore del panel para abrir `https://explore.ghost.org/` en una pestaña nueva, con `noopener,noreferrer`. No cambia CSP, autenticación ni versiones. Conserva el JS anterior, comprueba sintaxis y coincidencia exacta; versiones incompatibles abortan sin escribir. `apply_ghost_overrides.sh` lo reaplica en su ciclo existente tras recreación de Coolify, sin reiniciar por este parche. Si el panel ya estaba abierto, recargar sin caché para recibir el JS actualizado. El acceso directo antiguo `#/explore` sigue siendo la ruta nativa; usar el botón Explore para abrir el directorio externo.

## Apertura con vigencia (1.5.5)
La apertura selecciona hasta cuatro noticias de las últimas 48 horas, prioriza destacadas y fecha de publicación; excluye #boletin. Editar no renueva vigencia. Sin noticias recientes muestra aviso y últimas publicaciones. Fecha y autor aparecen antes del titular principal.

## TikTok mediante Buffer (2026-10-17)
`buffer_tiktok.py` reutiliza la cola de X en solo lectura y publica únicamente en el canal TikTok @tuhoynoticias. Servicio `tuhoy-buffer-tiktok.service`, timer cada 15 min. Sustituye solo la entrada de cron anterior de TikTok, no otras redes. La clave limitada de Buffer vence el 16-nov-2026 y está cifrada mediante systemd-creds fuera del repositorio; systemd la entrega al proceso como credencial temporal. Se conserva estado local ignorado por Git. Una respuesta incierta o un error de publicación detienen nuevos envíos para evitar duplicados; revisar journal y reconciliar antes de reanudar. Ejecuciones sin noticias elegibles no consumen API. Una aceptación de Buffer no equivale a publicación confirmada en TikTok. Reversión: deshabilitar timer y restaurar únicamente la línea TikTok del respaldo de crontab en `/home/raul/tuhoy-buffer-backup-20261017`.

## Vídeo editorial automático en TikTok (2026-10-17)
El canal de Buffer ahora recibe vídeos H.264/AAC verticales de cuatro escenas. Todas incluyen la foto real del artículo, crédito, fecha, frases extraídas sin reescritura generativa, voz sintética local y texto sincronizado. Si falta imagen, texto suficiente, voz o vídeo, no se publica una foto como alternativa.

Generación: `tiktok_video.py`, runtime aislado en `/home/raul/.local/share/tuhoy-video/runtime`, Piper `es_MX-ald-medium` y FFmpeg. La voz local es diferente de Paulina de macOS usada en la primera maqueta. No se usan servicios nuevos de pago. Una sola foto disponible puede repetirse con distinto encuadre; no se fabrican fotografías de hechos reales.

Estado de dependencias: lock en `deploy/tiktok-video-requirements.lock`, hashes de voz en `deploy/tiktok-voice-sha256.txt`; pip-audit del runtime sin vulnerabilidades conocidas al instalar. Los MP4 se sirven desde el volumen de medios de Ghost bajo `/content/media/`; el caché de trabajo `data/tiktok-media/` no va a Git. El servicio permite hasta 12 minutos de arranque para generar y enviar, con prioridad reducida. La clave Buffer conserva vencimiento 16-nov-2026.

### Voz aprobada: Kokoro Alex (17-oct-2026)
La narración nueva usa Kokoro-82M v1.0, voz `em_alex`, idioma español y velocidad 1.0, elegida por Raul tras escuchar las muestras. El motor ONNX corre localmente con dos hilos; no usa una API de pago. `kokoro_voice.py` genera las cuatro pistas de voz y valida audio finito/no silencioso antes del montaje. La versión de voz forma parte de la clave de caché, evitando reutilizar vídeos narrados con Piper. Los tiempos del vídeo se recalculan a partir de cada WAV real. Se conservan todas las imágenes, el diseño y los horarios. Lock/hashes en deploy/kokoro-*. Piper y el respaldo se conservan para reversión; no hay fallback silencioso entre voces.

## SEO técnico (17-oct-2026)
- Tema 1.5.6: sitemap News limitado a últimas 48 h, sin boletines ni resúmenes automáticos; conserva hasta 100 URLs, suficiente para la cadencia actual. No cambia el sitemap general ni retira artículos históricos del sitio.
- `section-head` usa `section_url`, evitando colisión con el helper `url` de Ghost; cabeceras y Más noticias apuntan a categorías.
- Redirección permanente 308 de HTTP/www a HTTPS sin www: `deploy/traefik-tuhoy-canonical.json`. Copia activa en `/data/coolify/proxy/dynamic/tuhoy-canonical.yaml`; el proveedor file de Traefik la recarga sin reinicio. El filtro CF-Visitor conserva el protocolo original del visitante detrás de Cloudflare y evita bucles HTTPS. Solo coincide con los hosts TuHoy. Reversión: retirar solo ese archivo dinámico.
- Imágenes: se prefieren variantes srcset declaradas de la misma foto, con al menos 1200 px reales cuando la fuente las proporciona. Se verifican dimensiones; no se inventan URLs ni se amplían fotos pequeñas. Algunas fuentes solo ofrecen 960/1024 px: esos originales se conservan y no se afirma que cumplan la recomendación Discover.

## Portada editorial 1.7 (2026-10-22)
La apertura presenta el titular junto a la fotografía en escritorio y antes de ella en móvil, con tres noticias en «Lo esencial de hoy». El bloque «Hoy en TuHoy» muestra fechas de publicación, sin presentar noticias antiguas como alertas urgentes. El acceso al boletín y al canal existente de WhatsApp aparece después de la apertura.

El formulario usa el flujo nativo de miembros de Ghost: solicita el correo y muestra carga, error o la petición de confirmar por correo. No crea un proveedor de correo adicional. Los miembros autenticados ven acceso a su cuenta. El enlace de privacidad se conserva; el formulario no añade suscripciones por defecto fuera del flujo de Ghost.

Para mostrar «Vivir en Estados Unidos», la redacción debe publicar artículos con la etiqueta pública `vida-practica`. Para «Historias de nuestra comunidad», usar `comunidad`. Cada bloque aparece solo cuando tiene publicaciones; las noticias, fotos y autores de la maqueta no se publican como contenido real. Navigation sigue siendo la configuración editorial de Ghost, sin sobrescritura por el tema.

La cabecera conserva su reducción animada con espacio reservado para evitar saltos. Antes de desplegar, validar con GScan para Ghost 6; después, comprobar portada, artículo, sección, menú móvil, Portal y formulario. Reversión de esta edición: volver a subir y activar el tema guardado en `/home/raul/tuhoy-design-backup-20261022/theme-before.zip`, sin restaurar bases de datos, colas ni configuración de miembros.

## Controles editoriales y salud — 23-oct-2026
Las notas sensibles requieren revisión humana en Ghost. Las fotos de terceros requieren autorización o licencia registrada; existe alternativa gráfica propia identificada. El cupo cuenta borradores retenidos, la edición usa bloqueo exclusivo y Ghost tiene chequeo HTTP real persistido en Coolify. Detalles de operación, pruebas y reversión: [HARDENING-2026-10-23](docs/HARDENING-2026-10-23.md).

## Threads y YouTube
Trabajador Buffer adicional para Threads y YouTube Shorts, con estados separados y sin recuperar noticias históricas. YouTube conectado y timer activo; Threads pendiente de autorización del propietario. [Estado e instalación](docs/THREADS-YOUTUBE.md).

## Preferencia vigente de publicación automática — 2026-10-23
Por instrucción expresa del propietario se retiró la aprobación humana por sensibilidad. Las notas verificadas automáticamente se publican, también sobre inmigración, salud, elecciones u otros temas sensibles. Si la revisión automática queda sin resolver, se omite la nota y se marca procesada para evitar regenerarla; no se crea borrador ni tarea de revisión humana. Los borradores históricos se conservan sin publicarlos retroactivamente. Esta regla sustituye la retención por tema sensible descrita anteriormente. La IA no garantiza exactitud absoluta.

La [guía de operación](docs/OPERACION.md) describe el tema 1.7.6, la investigación editorial y la medición de audiencia.
