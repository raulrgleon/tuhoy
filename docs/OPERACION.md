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
