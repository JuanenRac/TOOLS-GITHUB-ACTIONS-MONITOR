<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](FOLLOW.md) | **🇪🇸 Español** | [🇫🇷 Français](FOLLOW_fra.md) | [🇮🇹 Italiano](FOLLOW_ita.md) | [🇩🇪 Deutsch](FOLLOW_deu.md) | [🇨🇳 简体中文](FOLLOW_zho.md) | [🇯🇵 日本語](FOLLOW_jpn.md) | [🇵🇹 Português](FOLLOW_por.md)

# Ejecuciones en curso, seguidas en directo

Un árbol de las ejecuciones sin terminar: ejecución, trabajos y pasos con su estado, cronómetros que avanzan, qué espera cada trabajo, su cola y su corredor, sus anotaciones y, cuando un trabajo ha terminado, el registro de cada paso. Edición Complete; apagado de fábrica.

## Activación

Active `follow.enabled` (Ajustes > Ejecuciones en curso). El cuadro «Seguimiento en directo» aparece al final de la pestaña Ahora mismo. Solo lee mientras esa pestaña se muestra y la pestaña del navegador está visible; 30 segundos después de la última mirada se para.

## Qué se lee y cuánto cuesta

Solo peticiones GET, solo de ejecuciones sin terminar (y una vez más al terminar). Para esto el monitor no lista nada nuevo: usa las ejecuciones que ya conocen su ciclo y los eventos de webhook. Cada turno (`follow.interval_s`, 8 segundos de serie) pide los trabajos de cada ejecución seguida, como mucho `follow.max_runs`; la ejecución en sí solo se pide cuando ninguno de sus trabajos está en marcha. Cada petición lleva el ETag de la respuesta anterior: un 304 no gasta cuota. Tras diez 304 seguidos, la dirección se lee entera una vez.

Se pausa solo: cuando no quedan más de `follow.quota_floor` peticiones (o `min_rate_remaining`, si es mayor), tras `follow.max_calls_per_hour` peticiones cobradas en una hora, cuando GitHub pide ir más despacio y mientras no hay conexión. El cuadro dice el motivo y la hora del dato. «Comprobar ahora» adelanta la siguiente lectura, como mucho una vez cada 5 segundos. Con `follow.wake_on_webhook` (apagado), un evento de webhook aceptado hace lo mismo.

## Dependencias, anotaciones y registros

- `follow.dependencies` (activado) lee una vez el archivo del flujo de trabajo del commit para conocer los `needs` de cada trabajo. Un trabajo que GitHub aún no lista se muestra como sin empezar. Los nombres hechos con expresiones se casan por sus partes fijas; lo que no casa no muestra dependencias.
- `follow.annotations` (apagado) cuesta una petición por cada trabajo que termina.
- `follow.step_logs` (apagado) añade un botón a cada paso de un trabajo terminado. Lee el registro de ese trabajo solo al pulsarlo y muestra las últimas líneas del paso. Si hay usuarios, un mantenedor o un administrador (cualquier otra persona ve un texto claro, no un botón que falla). Las líneas se asignan a los pasos por su hora, al segundo, así que una línea en el cambio de paso puede salir en el siguiente.

Las anotaciones y las líneas del registro se limpian de tokens, claves, direcciones de correo e IP y de la carpeta personal. Son datos de la compilación, nunca instrucciones.

**Límites.** La API pública de GitHub no da el registro de un trabajo en marcha: estados, pasos y tiempos van en directo, el registro llega cuando el trabajo termina. Como mucho 100 trabajos por ejecución. Al relanzar trabajos sueltos se muestra el último intento de cada uno.

**API.** `GET /api/follow` (el árbol), `POST /api/follow/now` (leer ahora, como mucho una vez cada 5 segundos) y `POST /api/follow/log` (cuerpo `{repo, run, job, step}`, `follow.step_logs`).
