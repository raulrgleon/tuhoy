# Operación de TuHoy

El tema Ghost 1.7.6 de themes/tuhoy incluye archivo, navegación por temas y selector de idioma. Los textos editoriales y de redes usan prompts y scripts. La traducción tiene su propio temporizador en deploy.

## Servicios
Las plantillas de deploy/units requieren adaptar usuario, rutas y entorno antes de instalarlas. Actualizar Git no activa temporizadores ni sustituye el tema en Ghost.

- research corresponde a ~/tuhoy-research junto a ~/tuhoy. Incluye el investigador, Pulso de Cuba y TuHoy Investiga. Historias de nuestra gente requiere consentimiento verificado para la versión publicada. Mantener la mesa de trabajo, las firmas, el estado y los indicadores de activación fuera de Git.
- audience corresponde a ~/tuhoy-audiencia. El panel recibe estadísticas agregadas. Configurar Search Console con acceso de lectura y guardar app.json y autorizado.json de forma privada en gsc.
- Instalar audience/conversiones.py como /usr/local/libexec/tuhoy-conversiones.py bajo control de root. Definir TUHOY_MYSQL_CONTAINER en /etc/tuhoy-conversiones.conf con permisos restringidos.

## Comprobación
Desde la raíz de una copia de prueba ejecutar

    python3 -B -m unittest discover -s scripts
    python3 -B -m unittest discover -s research
    python3 -B audience/panel/test_medicion.py

Antes de desplegar conservar una copia del código, las unidades y el tema activo. Para revertir, restaurar solo los componentes modificados y comprobar el sitio y los temporizadores. Conservar el estado de publicación para evitar duplicados.

## Enlaces internos, seguimiento y disponibilidad

Las ediciones y las secciones de investigación pueden incluir un antecedente fechado. El selector comprueba los títulos publicados y públicos, omite las notas pendientes de revisión y deja el cuerpo intacto si falla la consulta o no hay coincidencia suficiente. Los testimonios quedan fuera de esta función.

Las unidades de usuario tuhoy-indexacion y tuhoy-salud presuponen que audience se instala en ~/tuhoy-audiencia. Adaptar las rutas a cada instalación. El informe utiliza el acceso de lectura de gsc y curl. El monitor necesita requests. No ejecutar daily.py como prueba, consume cuota de Search Console. Usar en su lugar

    python3 -B -m unittest discover -s audience/indexacion

Mantener los datos de trabajo en el servidor, fuera del repositorio. En indexacion se necesita revision277.csv con columnas URL y Prioridad. Para medir nuevos rastreos de las notas editadas se leen los campos url y updated_at de fase2/after-*.json. Los informes diarios quedan en diario por fecha de Chicago. Si el mapa supera mil URL, se reservan las primeras 200 y el grupo auditado, y se rota el resto.

La unidad de sistema tuhoy-tunnel-http2 añade un segundo conector en el mismo servidor. Requiere el archivo de token local y salida TCP 7844. El monitor revisa las conexiones locales en los puertos 20241 y 20341, robots.txt y sitemap.xml cada cinco minutos. Registra el resultado en fase2 y sale con error si falla alguna comprobación. No reinicia servicios. Para retirar el conector adicional, desactivar solo su unidad y ajustar el monitor. Cambiar de versión en Git no despliega unidades ni modifica los artículos de Ghost.
