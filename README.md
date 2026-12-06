# Clarosur Construcciones

Réplica estática de las diez páginas públicas de Clarosur. El sitio usa HTML, CSS y JavaScript vanilla. Las tipografías, imágenes y videos se sirven desde el repositorio.

## Vista local

Ejecuta `python -m http.server 8080 --bind 127.0.0.1` desde la raíz y abre [localhost:8080](http://localhost:8080/). No se requiere instalar paquetes ni compilar.

Para ejecutar las pruebas de navegador, instala Playwright para Python en tu entorno de pruebas y ejecuta `python tests/browser_smoke.py`. Las pruebas usan Chrome instalado y simulan EmailJS sin enviar correos.

## Publicación en Vercel

Al importar el repositorio en Vercel, usa su raíz como **Root Directory**. `vercel.json` selecciona **Other** y sirve el sitio directamente desde esa carpeta, sin instalación, compilación ni variables de entorno. `.vercelignore` excluye las pruebas y este README.

Vercel redirige la versión sin barra final de cada página a la ruta con barra del sitemap. Por ejemplo, `/landing/remodelaciones` redirige a `/landing/remodelaciones/`. Esto conserva la navegación y las rutas relativas de los recursos. Configura `www.clarosur.cl` como dominio principal en Vercel y redirige `clarosur.cl` hacia él. Las URLs canónicas, el sitemap y `robots.txt` apuntan a `https://www.clarosur.cl`.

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

Los nueve formularios de cotización usan la plantilla original `formulario-clarosur` (`template_tjnet8s`) de EmailJS. Si el envío falla o el script no carga, aparece un enlace para escribir a `obras@clarosur.cl`.

La plantilla usa el correo ingresado en el formulario (`{{reply_to}}`) como destinatario principal y dirección de respuesta, con copia a `obras@clarosur.cl`. **CCO** está vacío y la respuesta automática está desactivada. Si EmailJS tiene activa una lista de orígenes permitidos, el dominio desde el que se pruebe o use el formulario debe estar incluido.

Las diez páginas reutilizan el contenedor `GTM-PFK27GSR`. Su JavaScript se activa en `https://www.clarosur.cl` y `https://clarosur.cl`. Los clics en `tel:+` y `wa.me` activan las conversiones de contacto. La conversión de cotización usa el evento personalizado `quote_submission_success`, que el formulario agrega a `dataLayer` después de una respuesta exitosa de EmailJS.
