# Clarosur Construcciones

Réplica estática de las diez páginas públicas de Clarosur. El sitio usa HTML, CSS y JavaScript vanilla. Las tipografías, imágenes y videos se sirven desde el repositorio.

## Vista local

Ejecuta `python -m http.server 8080 --bind 127.0.0.1` desde la raíz y abre [localhost:8080](http://localhost:8080/). No se requiere instalar paquetes ni compilar.

Para ejecutar las pruebas de navegador, instala Playwright para Python en tu entorno de pruebas y ejecuta `python tests/browser_smoke.py`. Las pruebas usan Chrome instalado y simulan WhatsApp localmente.

## Publicación

Publica `index.html`, `assets/`, las carpetas de las páginas, `robots.txt` y `sitemap.xml` en un alojamiento estático con soporte para `index.html` en directorios. Mantén la estructura de carpetas y configura la redirección de `/nosotros` a `/nosotros/` y el equivalente para las demás rutas si el alojamiento no la hace por defecto. Las URLs canónicas, el sitemap y `robots.txt` usan como dominio final `https://www.clarosur.cl`.

| Sección | Ruta |
| --- | --- |
| Inicio | `/` |
| Nosotros | `/nosotros/` |
| Proyectos | `/proyectos/` |
| Servicios | `/servicios/` |
| Cotiza | `/cotiza/` |
| Términos y Condiciones | `/terminos-y-condiciones/` |
| Remodelaciones | `/landing/remodelaciones/` |
| Ampliaciones | `/landing/ampliaciones/` |
| Construcciones | `/landing/construcciones/` |
| Terrazas | `/landing/terrazas/` |

Los formularios abren WhatsApp de Clarosur con los datos ingresados. El visitante revisa y envía el mensaje en WhatsApp. Si el formulario no está disponible, un enlace abre el chat directo. El envío por correo del sitio de referencia requeriría un servicio de recepción.
