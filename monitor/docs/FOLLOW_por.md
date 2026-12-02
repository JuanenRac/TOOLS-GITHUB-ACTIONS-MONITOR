<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](FOLLOW.md) | [🇪🇸 Español](FOLLOW_spa.md) | [🇫🇷 Français](FOLLOW_fra.md) | [🇮🇹 Italiano](FOLLOW_ita.md) | [🇩🇪 Deutsch](FOLLOW_deu.md) | [🇨🇳 简体中文](FOLLOW_zho.md) | [🇯🇵 日本語](FOLLOW_jpn.md) | **🇵🇹 Português**

# Execuções em curso, acompanhadas em direto

Uma árvore das execuções por terminar: execução, tarefas e passos com o seu estado, cronómetros que avançam, o que cada tarefa aguarda, a sua fila e o seu runner, as suas anotações e, depois de uma tarefa terminar, o registo de cada passo. Edição Complete; desligado por predefinição.

## Ativação

Ligue `follow.enabled` (Definições > Execuções em curso). A caixa «Acompanhamento em direto» aparece no fim do separador do momento atual. Só lê enquanto esse separador estiver à vista e o separador do navegador estiver visível; 30 segundos depois do último olhar, para.

## O que é lido e quanto custa

Apenas pedidos GET, apenas de execuções por terminar (e mais uma vez quando terminam). O monitor não lista nada de novo para isto: usa as execuções que o seu ciclo e os eventos de webhook já conhecem. Cada ronda (`follow.interval_s`, 8 segundos por predefinição) pede as tarefas de cada execução acompanhada, no máximo `follow.max_runs`; a própria execução só é pedida quando nenhuma das suas tarefas está em curso. Cada pedido leva o ETag da resposta anterior: um 304 não gasta quota. Depois de dez 304 seguidos, o endereço é lido por inteiro uma vez.

Faz pausa sozinho: quando não restam mais de `follow.quota_floor` pedidos (ou `min_rate_remaining`, se for maior), após `follow.max_calls_per_hour` pedidos contabilizados numa hora, quando o GitHub pede para abrandar e enquanto não há ligação. A caixa indica o motivo e a hora dos dados. «Verificar agora» antecipa a leitura seguinte, no máximo uma vez a cada 5 segundos. Com `follow.wake_on_webhook` (desligado), um evento de webhook aceite faz o mesmo.

## Dependências, anotações e registos

- `follow.dependencies` (ligado) lê uma vez o ficheiro do fluxo de trabalho do commit para conhecer os `needs` de cada tarefa. Uma tarefa que o GitHub ainda não lista é mostrada como por iniciar. Os nomes feitos com expressões são associados pelas partes fixas; o que não for associado não mostra dependências.
- `follow.annotations` (desligado) custa um pedido por cada tarefa que termina.
- `follow.step_logs` (desligado) acrescenta um botão a cada passo de uma tarefa terminada. Lê o registo dessa tarefa apenas quando premido e mostra as últimas linhas do passo. Quando há utilizadores, um responsável ou um administrador (qualquer outra pessoa vê um texto claro, não um botão que falha). As linhas são atribuídas aos passos pela hora, ao segundo, pelo que uma linha na mudança de passo pode aparecer no seguinte.

As anotações e as linhas do registo são limpas de tokens, chaves, endereços de correio e IP e da pasta pessoal. São dados da compilação, nunca instruções.

**Limites.** A API pública do GitHub não fornece o registo de uma tarefa em curso: estados, passos e tempos são em direto, o registo chega quando a tarefa termina. No máximo 100 tarefas por execução. Depois de repetir tarefas isoladas, é mostrada a última tentativa de cada uma.

**API.** `GET /api/follow` (a árvore), `POST /api/follow/now` (ler agora, no máximo uma vez a cada 5 segundos) e `POST /api/follow/log` (corpo `{repo, run, job, step}`, `follow.step_logs`).
