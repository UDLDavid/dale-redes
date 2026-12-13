# Roadmap al día con la visión de DALE (issue #13)

Diseño corto. Petición `8a4af2ea`. Estructura aprobada por la persona el 2026-12-13.

## Intención

`docs/roadmap.md` se escribió antes de tener servidor y antes de conocer la visión entera de
DALE. Hoy dice que falta contratar el VPS, no tiene sitio para varias piezas de
infraestructura y no recoge ni la lectura de grupos de WhatsApp ni la web pública. El equipo
tiene que poder leerlo y saber qué toca después y por qué.

La visión, en palabras de la persona: DALE es una cartelera deportiva de Cuba. La aplicación
es para sus administradores: gestionan los anuncios y, con un botón, los publican en todas las
redes. También leerá eventos de grupos de WhatsApp y de los feeds de páginas de Facebook e
Instagram (gimnasios, organizaciones deportivas). Más adelante habrá un sitio web con los
eventos concentrados, usuarios, suscripciones a eventos y notificaciones.

## Objetivos

- **Fase 0, hecha salvo las cuentas.** El servidor está desplegado en el VPS actual detrás de
  Caddy ([despliegue.md](../../despliegue.md)) y la política de privacidad está publicada
  (#6, #14). Quedan las cuentas:
  - de Meta: la página de Facebook, el Instagram profesional vinculado y la app de Meta;
  - el bot de Telegram (canal o grupo sin decidir; se recomienda canal, porque solo publica
    DALE);
  - el número dedicado y el canal de WhatsApp;
  - como opcionales, Bluesky (contraseña de aplicación) y Threads (la misma app de Meta).
- **Fase 1, publicador en borrador.** Además de lo que ya tiene:
  - el evento se guarda aparte, y de él salen las publicaciones de cada red, para que la web
    pública reutilice los mismos eventos;
  - las imágenes subidas se guardan en un volumen y se sirven en una URL pública (Instagram
    solo acepta un JPEG en una URL pública);
  - copias de seguridad diarias de Postgres y de las imágenes.
- **Fase 2, Telegram.** Añadir los avisos al equipo cuando un envío falla.
- **Fase 3, Meta.** Añadir:
  - los tokens cifrados en la base de datos, con aviso cuando estén por caducar;
  - el botón «publicar en todas»;
  - Threads y Bluesky como opcionales.
- **Fases 4 a 6:** sin cambios de fondo.
- **Fase 7, más fuentes.** Añadir la lectura de grupos de WhatsApp con WAHA, con el número
  dedicado unido a los grupos elegidos y el riesgo de [whatsapp.md](../../whatsapp.md).
- **Fase 8, nueva: web pública.** Cartelera de eventos, usuarios, suscripciones a eventos y
  notificaciones, en el mismo proyecto Django para reutilizar los eventos. Al construirla se
  amplía la política de privacidad.
- **`docs/decisiones.md`.** Una entrada nueva con fecha 2026-12-13 que diga que el servidor
  está desplegado en el VPS actual. La entrada antigua no se borra (regla del documento).
- **Issue #8.** Un comentario que diga que el formulario guarda un evento aparte de sus
  publicaciones por red, con el enlace al roadmap.

## No objetivos

- Cambiar `docs/investigacion.md`, `docs/redes.md` o `docs/whatsapp.md`.
- Abrir issues nuevos para las piezas añadidas: se abren al llegar a su fase.
- Decidir entre canal y grupo de Telegram.

## Anti-objetivos

- El roadmap no menciona la publicidad ni los anuncios de pago.
- Ninguna parte del roadmap dice que falte contratar el servidor.

## Enfoques

1. **Editar el roadmap existente, fase por fase (elegido).** Mantiene el formato de cada
   fase (lista y «Hecho cuando») y los enlaces que ya apuntan a él.
2. Reescribirlo desde cero. Descartado: perdería el razonamiento y los enlaces de cada fase
   sin ganar nada.

## Para quien construya

- Cada fase conserva su «Hecho cuando». La fase 8 lleva uno nuevo: un visitante ve la
  cartelera y se suscribe a un evento.
- En la fase 1, los issues abiertos (#7 a #10) se citan junto a su pieza.
- «Fuera del alcance por ahora» se queda con los roles finos y las métricas.
- Hecho cuando el roadmap cumple los objetivos, `decisiones.md` tiene la entrada nueva, el
  issue #8 tiene el comentario y CI pasa.
