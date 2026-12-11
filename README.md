# dale-redes

Herramienta para que el equipo de DALE gestione sus publicaciones en redes sociales y
descubra eventos deportivos leyendo otras redes.

Estado: **investigación y diseño**. Aún no hay código.

## Qué hará

- **Publicador web con usuarios.** Un formulario fijo por publicación que se convierte en
  plantilla con el mismo estilo siempre, adaptada al formato de cada red. Borradores,
  publicación inmediata y programada en Telegram, Facebook, Instagram y WhatsApp.
- **Lector de redes.** Sigue canales, grupos y cuentas, filtra lo que llega y pide a un LLM
  (DeepSeek) que detecte eventos deportivos; las propuestas aparecen en el publicador para
  que el equipo las revise.
- **Un VPS** con Docker Compose: la web, la base de datos, el worker que publica y lee, y
  los conectores de cada red.

## Documentos

- [Investigación de viabilidad](docs/investigacion.md): qué permite cada red, riesgos,
  alternativas y arquitectura propuesta.
- [Roadmap](docs/roadmap.md): fases, de la fase 0 (decisiones y cuentas) al lector
  calibrado.

## Resumen de la investigación

| Red | Publicar | Leer |
|---|---|---|
| Telegram | Sí (Bot API oficial) | Sí (Telethon, cuenta dedicada) |
| Facebook (página) | Sí (Graph API, sin revisión para páginas propias) | Difícil (requiere revisión de Meta) |
| Instagram | Sí, siempre con imagen | Parcial (solo cuentas profesionales) |
| WhatsApp | Solo por vía no oficial (WAHA), con riesgo de bloqueo del número | — |

## Método de trabajo

Cada petición se parte en issues y cada issue se trabaja en su rama y su PR, con el
método de delfoss.
