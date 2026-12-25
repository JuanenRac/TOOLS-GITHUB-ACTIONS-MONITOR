<!-- =============================================================================
TOOLS-GITHUB-ACTIONS-MONITOR
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/GITHUB_ACTIONS_MONITOR_BANNER.svg" alt="GitHub Actions Monitor" width="100%">
</p>

# GitHub Actions Monitor

<p align="center">
  <a href="README.md">🇺🇸 English</a> |
  <a href="README_spa.md">🇪🇸 Español</a> |
  <a href="README_fra.md">🇫🇷 Français</a> |
  <a href="README_ita.md">🇮🇹 Italiano</a> |
  <a href="README_deu.md">🇩🇪 Deutsch</a> |
  <a href="README_zho.md">🇨🇳 简体中文</a> |
  <a href="README_jpn.md">🇯🇵 日本語</a> |
  <b>🇵🇹 Português</b>
</p>

<p align="center">
  <a href="https://github.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/releases/latest"><img src="https://img.shields.io/github/v/release/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR?label=version&color=2EE6A6" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL-3.0-or-later">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB.svg" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Dependencies-none-2EE6A6.svg" alt="No dependencies">
  <img src="https://img.shields.io/badge/Languages-8-FFB300.svg" alt="8 languages">
  <img src="https://img.shields.io/badge/Tests-7100_passing-brightgreen.svg" alt="7100 tests (exact)">
</p>

> Vigia os workflows de todos os seus repositórios e diz-lhe, numa página local, o que está a vermelho, o que está encravado e o que o espera.

O **GitHub Actions Monitor** é um pequeno programa que corre no seu próprio computador. Pergunta ao GitHub, com o seu próprio acesso `gh`, as últimas execuções de cada workflow dos seus repositórios, decide o que está mesmo a vermelho, avisa do que importa (segurança, higiene, versões prontas, quota) e mostra tudo numa página web que só o seu computador consegue abrir. Só precisa de Python e `gh`, por predefinição não guarda nenhum token e apenas lê.

## O que é

- **Um vigia que corre no seu computador**: lê os repositórios com o seu próprio acesso `gh` e diz o que está a vermelho, parado ou à sua espera.
- **Uma página local** em `127.0.0.1`, mais linha de comandos e vista de terminal. Só precisa de Python e `gh`.
- **Duas edições**: a *Lite* só observa as execuções. A *Complete* tem tudo o resto desta página.
- **Só leitura, salvo decisão sua**: as sentinelas apenas leem. As formas de escrever estão em [O que pode escrever no GitHub](#writes).
- **Os dados são seus**: ficam no seu computador. Tudo o que os envie para fora (notificações, IA, exportações) é ligado por si.

## O que faz

Como ler: tudo é **só da Complete**, salvo onde diz *ambas as edições*. **Desligado** significa que nada faz até o ligar.

### Vigiar

- **Vermelho ou não, uma só regra** (ambas as edições): a última execução terminada de cada workflow no ramo predefinido. As canceladas ou ignoradas nunca escondem uma falha anterior.
- **A página** (ambas as edições): em curso, em fila, histórico e gráficos, do telemóvel ao 4K, em oito idiomas, com Acerca de e Ajuda sem ligação.
- **Ecrãs de parede (desligados) e quiosque (desligado)**: visão geral, frota, agora e sentinelas; até três ecrãs da página ([SCREENS](monitor/docs/SCREENS_por.md)).
- **Quotas** (ambas as edições): minutos faturáveis, quota da API, concorrência e jobs perto do limite de 6 horas.
- **Linha de comandos** (alguns comandos também na Lite): `bin/monitor_cli.py` (`status`, `alerts`, `doctor`, `score`) com `--json` e códigos de saída estáveis ([CLI](monitor/docs/CLI_por.md)).

### Sentinelas e alertas

- **CI** (ligada): as verificações de execuções e workflows, alertas de segurança, higiene, versões prontas a publicar e compilações à espera de assinatura.
- **Collab, Security, cadeia de fornecimento e Delivery** (cada uma desligada): issues e pull requests que precisam de uma pessoa; Dependabot, análise de código e de segredos e regras de ramos ([guia](monitor/docs/SENTINEL_SECURITY_por.md)); ações não fixadas e permissões amplas ([guia](monitor/docs/SENTINEL_SUPPLY_por.md)); releases e etiquetas. O que não foi possível ler é nomeado, nunca contado como correto.
- **Analisador de workflows**: versões fixadas e permissões, mais regras opcionais sobre ataques reais, cada uma desligada até a ativar; uma ocorrência pode ser silenciada no próprio ficheiro ([guia](monitor/docs/CONSOLE_TOOLS_por.md)).
- **Uma lista de alertas** com filtro por origem e silêncios que terminam sozinhos.
- **CI externa** (desligada, só leitura): Buildbot, GitLab CI, Jenkins e Azure Pipelines. Testada apenas com servidores simulados; Jenkins e Azure são experimentais e têm interruptor próprio ([guia](monitor/docs/EXTERNAL_CI_por.md)).
- **Postura** (desligada, só leitura): como estão protegidos os repositórios e a organização, relacionado com OWASP e CIS. Não é uma certificação; as verificações de organização só foram testadas com respostas inventadas ([guia](monitor/docs/POSTURE_por.md)).

### Perceber

- **Pontuação** (ligada): de 0 a 100 com letra e tendência, ou «dados insuficientes» ([SCORE](monitor/docs/SCORE_por.md)).
- **Saúde** de cada repositório e da equipa, primeiro os que precisam de uma pessoa ([HEALTH](monitor/docs/HEALTH_por.md)).
- **Análise** (ligada): durações, fila, passos, workflows instáveis ou mais lentos. **Comparar períodos** (desligado).
- **Relatórios** a pedido, ou agendados (desligado) ([guia](monitor/docs/REPORT_SCHEDULE_por.md)). TXT, PDF ou JSON de um separador.
- **Falhas e lições** (ligado, local): um livro de falhas e um resumo antes do push ([LESSONS](monitor/docs/LESSONS_por.md)).
- **Transferências e tráfego** (desligado): histórico local com CSV; visitas e clones exigem permissão de push ([TRAFFIC](monitor/docs/TRAFFIC_por.md)).
- **Execuções em curso em direto** (desligado): árvore de execução, tarefas e passos com cronómetros, dependências e fila; registos quando uma tarefa termina ([FOLLOW](monitor/docs/FOLLOW_por.md)).
- **Frota por função e grupo**; APIs de leitura CCTray e de segurança (desligadas) ([guia](monitor/docs/FLEET_APIS_por.md)).

<a name="writes"></a>

### O que pode escrever no GitHub

As sentinelas e as vistas apenas leem. Isto escreve:

- **Ações da página** (desligadas): reexecutar, cancelar, fechar, fundir, aprovar, ativar ou lançar um workflow. Só as ações que permitir, e **cada uma é confirmada** depois de mostrar o que será enviado ([guia](monitor/docs/COLLABORATION_por.md)).
- **Comandos propostos pela IA** (desligado): uma pessoa aprova cada um.
- **Comandos em lote que escreve**: `dispatch --go`, `dispatch --real` e `finalize --execute`.
- **Automáticas, sem confirmação de cada vez** (cada uma desligada): uma reexecução de uma execução terminada pela infraestrutura (`teamwork.auto_rerun`, exige também as ações ligadas); pedir ao GitHub que reenvie entregas de webhook perdidas (`webhook.redeliver.enabled`); os webhooks temporários do transporte WebSocket.
- **Manter vivos os agendamentos** (desligado) apenas propõe; nada é enviado sem a sua confirmação. Não experimentado num repositório real.

As ações novas das vistas de colaboração só foram testadas com respostas inventadas.

### Avisar

- **Notificações** (desligadas): Telegram, Discord, Slack, Matrix, MQTT, ntfy, Teams, correio eletrónico, Apprise ou um endereço local; por utilizador no modo de equipa. Testadas com servidores simulados ([guia](monitor/docs/NOTIFICATIONS_por.md)).
- **Saídas** (desligadas): `ci_red.json`, métricas Prometheus e JSON para Grafana.
- **Webhook de entrada** (desligado): eventos assinados atualizam um repositório de imediato.
- **API de leitura v1**: abre-se sozinha quando o monitor corre como serviço, fechada para uma só pessoa ([guia](monitor/docs/API_V1_por.md)).

### IA (opcional)

- **Assistente, resumos e conversa** (desligados): um modelo local ou a API de um fornecedor. A chave fica numa variável de ambiente.
- **Análise das novas falhas** e **consultor** (cada um desligado): o modelo diz a causa, o local e o que fazer em cada nova falha real e aconselha sobre o que as sentinelas encontram, dentro dos seus próprios limites; nunca descarta nem altera nada ([guia](monitor/docs/AI_por.md)).
- **Painel da IA** (desligado): um separador com o que a IA diz (execuções a vermelho, conselhos, resumos, respostas) e o gasto face aos limites, opcionalmente num ecrã de parede, onde escrever tem um interruptor à parte ([guia](monitor/docs/AI_por.md)).
- **Propostas**: a IA sugere, as pessoas decidem; nunca executa um comando sozinha ([guia](monitor/docs/ASSISTANT_por.md)).
- **Para ferramentas de IA externas**: um servidor MCP que inicia (só leitura por predefinição; planear uma ação por MCP está desligado e, mesmo assim, uma pessoa confirma-a no monitor), um feed, um fluxo em direto e duas skills ([SKILLS](monitor/docs/SKILLS_por.md)).

### Equipas, telemóveis e serviço

- **Várias contas**, um processo cada; ficheiros ou SQLite ([ACCOUNTS](monitor/docs/ACCOUNTS_por.md), [STORAGE](monitor/docs/STORAGE_por.md)).
- **Modo de equipa** (desligado): utilizadores e funções. **Modo de rede** (desligado): acesso a partir de outro dispositivo, com token.
- **Telemóvel** (desligado): instalar a página como aplicação e emparelhá-la com um código QR. Uma aplicação Android nativa **não está disponível**: o repositório dela só tem a estrutura inicial.
- **Serviço**: imagem Docker oficial, Compose e uma unidade systemd ([guia](monitor/docs/DEPLOYMENT_por.md)).
- **Demonstração pública**: uma cópia estática com dados inventados que pode construir; nada a publica sozinho.

### Alargar, verificar e cumprir

- **Plugins** (desligados): dois oficiais e os assinados por outras pessoas. Uma assinatura não é um isolamento, e no Windows e no macOS um plugin mantém o acesso à rede ([guia](monitor/docs/PLUGINS_por.md)).
- **Segredos** (desligado): o token do GitHub no porta-chaves do sistema, ou lido do Vault, SOPS, Bitwarden ou de um cofre de segredos na nuvem. Testado apenas com servidores simulados e um Vault de desenvolvimento.
- **Conformidade** (desligada): modo estrito só de leitura (recusa qualquer escrita no GitHub), política de rede, relatório, retenção, retenção legal e registo de ações assinado ou exportado. O registo em si está ligado. Não é uma certificação ([guia](monitor/docs/COMPLIANCE_por.md)).
- **Releases assinadas**: desde a 2.2.0 o atualizador verifica a assinatura. Uma 2.1.x instalada não a verifica nesse primeiro salto ([UPDATE](monitor/docs/UPDATE_por.md)).
- **Aviso de versão nova** (ligado): nunca instala sozinho.

## O que poupa

Usar o monitor em vez de consultar o Actions à mão poupa tempo. É uma **estimativa, não uma medição**: cerca de **85-95 % do tempo gasto a vigiar a CI e a triar falhas** e, em consequência, cerca de **15-25 % da produtividade global de uma equipa** que trabalha com muitos repositórios. Pressupõe que, sem o monitor, alguém abre o separador Actions de cada repositório para ver o que está a vermelho e lê cada registo falhado para encontrar a causa, que há falhas todas as semanas e que vigiar e triar ocupa entre um sexto e um terço do tempo de trabalho (os dois números só concordam com este pressuposto). Com poucos repositórios, ou se hoje ninguém vigia à mão, a poupança é muito menor.

| Tarefa | Sem o monitor | Com o monitor | Poupança estimada |
| --- | --- | --- | --- |
| Vigiar cada fluxo de trabalho de cada repositório | Abrir vezes sem conta o separador Actions de cada repositório | Uma página e uma lista de alertas que se atualizam sozinhas | 85-95 % |
| Decidir o que está mesmo a vermelho | Comparar execuções a olho (as canceladas e ignoradas escondem falhas) | Uma regra: a última execução concluída de cada fluxo no ramo predefinido | 85-95 % |
| Encontrar a causa de uma execução falhada | Abrir a execução, a tarefa e o registo | O alerta já nomeia o fluxo e a falha, com as lições que lhe correspondem | 85-95 % |
| Saber a tempo de uma falha | Dar por ela mais tarde, ou quando alguém avisa | Alertas, notificações e um resumo para as ferramentas de IA | 85-95 % |
| Não repetir um erro conhecido, segurança, higiene e versões prontas | Depende da memória e de revisões manuais | Biblioteca de lições e sentinelas | Não quantificado |

Método, pressupostos e como medi-lo na sua própria utilização: [`monitor/docs/PRODUCTIVITY_por.md`](monitor/docs/PRODUCTIVITY_por.md).

## Num relance

| | |
|---|---|
| **Versão** | **2.2.6** · [todas as versões](https://github.com/JuanenRac/TOOLS-GITHUB-ACTIONS-MONITOR/releases) |
| **Requisitos** | Python 3.11+ e a CLI do GitHub (`gh auth login`); mais nada (a vista de consola usa o pacote opcional `rich`) |
| **Abre** | uma página só em `127.0.0.1`, em oito idiomas |
| **Escreve no GitHub** | nunca a partir de uma sentinela; ações da página e da IA e comandos em lote pedem a sua confirmação; há poucas automáticas, todas desligadas ([lista](#writes)) |
| **Exporta** | `ci_red.json`, métricas Prometheus e JSON para o Grafana (tudo desligado até o ativar) |

<!-- glance:begin -->

**Medido hoje** (v2.2.6)

| | |
|---|---|
| **Maturidade** | functional |
| **Testes** | 7100 testes, exato, contado pelo executor de testes (`python -m unittest discover -s monitor/tests`) |
| **Definições** | 1366 definições, todas com ajuda |
| **Idiomas** | 8 (inglês, espanhol, alemão, francês, italiano, japonês, chinês e português) |
| **Testado no CI em** | ubuntu, windows, Python 3.11, 3.13 |

## Estado do projeto

Cada linha é uma parte deste repositório e a luz diz até onde chega hoje: o que os testes e o CI podem mostrar e o que correu de verdade, não o que está planeado.

🟢 Feito e verificado · 🟡 Funciona, com limites conhecidos · 🟠 Feito em parte ou ainda não verificado · 🔴 Por fazer ou a não funcionar

| Área | Estado | O que significa aqui |
|---|---|---|
| Monitor e página | 🟢 | Corre todos os dias numa conta real; os testes correm no CI em Ubuntu e Windows. |
| Sentinela (A1..A13) | 🟢 | Corre todos os dias numa conta real; os níveis e linhas são testados com fixtures. |
| Notificações | 🟡 | Testadas contra servidores simulados; nem todos os canais foram experimentados com o serviço real. |
| Ligação a uma ferramenta de IA e MCP | 🟡 | O feed, o estado, o fluxo, o hook e as ferramentas MCP são testados com um servidor real e um cliente simulado; nenhum utilizador independente os usou ainda. |
| Edição lite | 🟡 | Testada no CI e partilha os canais e definições da completa; pouco uso real até agora. |
| GitHub App, painel central e modo poupança | 🟠 | Novo: testado com servidores e ficheiros simulados; ainda não correu muito tempo com o serviço real. |
| Pontuação de cada conta | 🟡 | Testada com séries sintéticas, dados de teste e servidores simulados; ainda não foi observada durante semanas em contas reais. |
| Imagem Docker e modo de serviço | 🟡 | A imagem é construída e testada na CI (sem root, só de leitura, com um acesso revogado); ainda pouco tempo como serviço de longa duração. |
| Modo de equipa e várias contas | 🟡 | Testado com processos reais e utilizadores simulados; uma equipa real ainda não o usou durante muito tempo. |
| Armazenamento (ficheiros e SQLite) | 🟡 | Testado com os dois suportes e as migrações entre eles; uma base de dados com meses ainda não passou por uma atualização. |
| Linux e macOS | 🟠 | O Linux é testado só no CI; o macOS não é testado no CI por agora; o uso diário é no Windows. |

<!-- glance:end -->

## Arquitetura

<p align="center"><img src="images/architecture.svg" alt="Arquitetura" width="640"></p>

## Comece aqui: que edição?

| Se quer... | Arranque | Porta |
|---|---|---|
| ver o que corre e o que falha, nada mais (**comece aqui**) | `MONITOR_LITE_GITHUB_ACTIONS` | 8766 |
| toda a conta vigiada por si: alertas, versões, assinatura, prontidão, análise | `MONITOR_GITHUB_ACTIONS` (com a [sentinela](monitor/docs/SENTINEL_por.md)) | 8765 |

A janela da consola indica qual está a correr, no título e na primeira linha. Ainda tem dúvidas? `python bin/actions_monitor.py --demo` abre a página com dados inventados e `--doctor` verifica a sua instalação. [Os seus primeiros cinco minutos](monitor/docs/FIRST_STEPS_por.md)

## Início rápido

1. Instale o Python 3.11 ou superior e a [CLI do GitHub](https://cli.github.com/), e execute `gh auth login`.
2. Transfira este repositório (ou o zip da última release) e abra a pasta `monitor`.
3. Arranque-o: no Windows `MONITOR_GITHUB_ACTIONS.bat`, no Linux `./MONITOR_GITHUB_ACTIONS.sh`, no macOS duplo clique em `MONITOR_GITHUB_ACTIONS.command`, ou `python bin/actions_monitor.py` em qualquer sistema.
4. Abra o endereço que aparece (`http://127.0.0.1:<porta>`). No primeiro arranque cria `actions_monitor.json` a partir do exemplo.
5. Abra **Definições** para indicar a sua conta do GitHub, os ecossistemas (grupos de repositórios por prefixo do nome) e o resto.

> A atualizar de uma versão anterior à 1.5.0? [`monitor/docs/MIGRATING_por.md`](monitor/docs/MIGRATING_por.md)

## A edição lite

Um segundo produto, mais simples, no mesmo pacote: a página do que está a correr e do que falha, sem a sentinela. Para quem só quer vigiar os seus runs.

|  | Completa | Lite |
|---|---|---|
| Arranque | `MONITOR_GITHUB_ACTIONS` (`.bat` / `.sh` / `.command`) | `MONITOR_LITE_GITHUB_ACTIONS` (os mesmos três) |
| Porta | 8765 | 8766 |
| Separadores | Agora, Sentinela, Gráficos, Repositórios, Histórico, Definições | Agora, Gráficos, Repositórios, Histórico, umas Definições curtas |
| Cabeçalho | todos os mosaicos, prontidão, assinatura | em curso, em fila, falhas e êxitos de 24 h, minutos de cálculo, issues, vermelhos em main, repositórios, quota, ligação |
| Sentinela (alertas, versões, fila de assinatura, prontidão, linter) | sim | não: nem sequer é importada |
| Análise, notificações, webhook, IA, saídas Prometheus / Grafana | sim; a análise ligada, o resto desligado até o ligar | não: esses caminhos respondem 404 |
| Configuração | `actions_monitor.json` | `actions_monitor_lite.json` (criado no primeiro arranque; a sentinela está desligada nele) |
| Ficheiros de estado | `etag_cache.json`, `analytics_history.json`... | os mesmos nomes com o sufixo `_lite` |

[`monitor/docs/LITE_por.md`](monitor/docs/LITE_por.md)

## Capturas de ecrã

### A página

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_now_light.png"><img src="docs/screenshots/web_now_dark.png" alt="Agora" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_menu_groups_light.png"><img src="docs/screenshots/web_menu_groups_dark.png" alt="O menu em grupos: Vigiar, Sentinelas, Equipa, Relatórios e aprendizagem" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_palette_light.png"><img src="docs/screenshots/web_palette_dark.png" alt="A paleta Ctrl+K: uma caixa de pesquisa para qualquer separador, repositório ou ação" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_update_notice_light.png"><img src="docs/screenshots/web_update_notice_dark.png" alt="A janela que anuncia uma versão nova" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_ci_light.png"><img src="docs/screenshots/web_sentinel_ci_dark.png" alt="Sentinela: CI" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_external_ci_light.png"><img src="docs/screenshots/web_external_ci_dark.png" alt="Fontes de CI externas: o que diz cada uma e porque não foi possível ler alguma" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_collab_light.png"><img src="docs/screenshots/web_sentinel_collab_dark.png" alt="Sentinela: colaboração" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_delivery_light.png"><img src="docs/screenshots/web_sentinel_delivery_dark.png" alt="Sentinela de entrega: o que está construído mas ainda não foi entregue" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_supply_light.png"><img src="docs/screenshots/web_sentinel_supply_dark.png" alt="Sentinela da cadeia de fornecimento: ações não fixadas e permissões amplas" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_security_light.png"><img src="docs/screenshots/web_sentinel_security_dark.png" alt="Sentinela de segurança com resultados" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_posture_light.png"><img src="docs/screenshots/web_posture_dark.png" alt="Relatório de postura dos repositórios e da organização face a OWASP e CIS" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_compliance_light.png"><img src="docs/screenshots/web_compliance_dark.png" alt="Relatório de conformidade da instalação: cada linha verificada ou declarada" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_collaboration_light.png"><img src="docs/screenshots/web_collaboration_dark.png" alt="Vistas de colaboração: o que espera por uma pessoa e o que se pode fazer" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_roles_groups_light.png"><img src="docs/screenshots/web_roles_groups_dark.png" alt="Frota por função do workflow e por grupo" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_traffic_light.png"><img src="docs/screenshots/web_traffic_dark.png" alt="Transferências e tráfego: trinta dias de transferências, visitas e clones de cada repositório" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_follow_light.png"><img src="docs/screenshots/web_follow_dark.png" alt="Vista em tempo real: as execuções em curso, tarefa a tarefa e passo a passo, com o seu cronómetro" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_screen_group.png" alt="Ecrã de parede de um grupo" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_proposals_light.png"><img src="docs/screenshots/web_proposals_dark.png" alt="Propostas da IA decididas por uma pessoa" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_assistant_chat_light.png"><img src="docs/screenshots/web_assistant_chat_dark.png" alt="Conversa com a IA, com ferramentas só de leitura e as fontes lidas" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_extensions_light.png"><img src="docs/screenshots/web_extensions_dark.png" alt="Extensões: o que corre, com que permissões e o que está isolado" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_trend_light.png"><img src="docs/screenshots/web_sentinel_trend_dark.png" alt="Tendência diária: uma linha para cada valor" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_fleet_light.png"><img src="docs/screenshots/web_fleet_dark.png" alt="Frota: todos os repositórios num relance" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_reports_light.png"><img src="docs/screenshots/web_reports_dark.png" alt="Relatórios" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_report_dialog_light.png"><img src="docs/screenshots/web_report_dialog_dark.png" alt="Guardar o relatório de um separador: TXT, PDF ou JSON, com a janela Guardar como do navegador" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_theme_midnight.png" alt="A página inteira noutro tema (Midnight)" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_overview_1080p.png" alt="Ecrã de parede: visão geral" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_now_1080p.png" alt="Ecrã de parede: neste momento" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_sentinels_1080p.png" alt="Ecrã de parede: sentinelas" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_rotate.png" alt="Ecrã de parede que roda sozinho pelos três ecrãs" width="92%"></p>
<p align="center"><img src="docs/screenshots/web_screen_overview_midnight.png" alt="Ecrã de parede com o logótipo da organização e o seu próprio tema" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_alerts_light.png"><img src="docs/screenshots/web_alerts_dark.png" alt="Alertas: todas as sentinelas numa lista, com silêncios locais" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_light.png"><img src="docs/screenshots/web_sentinel_dark.png" alt="Sentinela" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_queue_light.png"><img src="docs/screenshots/web_sentinel_queue_dark.png" alt="Fila de assinatura (o mais urgente primeiro)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_analytics_light.png"><img src="docs/screenshots/web_sentinel_analytics_dark.png" alt="A12 · Análises: durações, tempo em fila, passos e workflows instáveis" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_sentinel_saved_light.png"><img src="docs/screenshots/web_sentinel_saved_dark.png" alt="Tempo poupado: uma estimativa em minutos por semana, tarefa a tarefa, na análise do sentinela de CI" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_charts_light.png"><img src="docs/screenshots/web_charts_dark.png" alt="Gráficos" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_compare_light.png"><img src="docs/screenshots/web_compare_dark.png" alt="Comparar períodos: este período face ao anterior" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_repositories_light.png"><img src="docs/screenshots/web_repositories_dark.png" alt="Repositórios" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_team_light.png"><img src="docs/screenshots/web_team_dark.png" alt="Equipa: a saúde dos repositórios, por ordem" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_history_light.png"><img src="docs/screenshots/web_history_dark.png" alt="Histórico" width="92%"></picture></p>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_about_light.png"><img src="docs/screenshots/web_about_dark.png" alt="Acerca de" width="92%"></picture></p>
<p align="center"><img src="docs/screenshots/web_updater.png" alt="O atualizador: todas as versões publicadas, para passar a qualquer uma delas" width="92%"></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_updates_light.png"><img src="docs/screenshots/web_updates_dark.png" alt="Menu Sistema, Atualizações: versão instalada e disponível" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_help_light.png"><img src="docs/screenshots/web_help_dark.png" alt="Ajuda, com pesquisa e sem ligação" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_basic_light.png"><img src="docs/screenshots/web_settings_basic_dark.png" alt="Definições · Básico: plano, quotas e descoberta" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_now_light.png"><img src="docs/screenshots/web_network_now_dark.png" alt="O modo rede: a barra vermelha persistente" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_notices_light.png"><img src="docs/screenshots/web_network_notices_dark.png" alt="A barra do pé: o aviso mais importante e a janela com todos" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_network_settings_light.png"><img src="docs/screenshots/web_network_settings_dark.png" alt="Definições · o modo rede com o seu aviso e o nome do proxy HTTPS" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_all_light.png"><img src="docs/screenshots/web_accounts_all_dark.png" alt="Todas as contas: um cartão por conta" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_one_light.png"><img src="docs/screenshots/web_accounts_one_dark.png" alt="A página de uma conta, com o seletor" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_accounts_live_light.png"><img src="docs/screenshots/web_accounts_live_dark.png" alt="Vista Ao vivo: o recetor de webhook e o modo de trabalho" width="92%"></picture></p>

<details><summary><b>Definições, subseparador a subseparador</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_interface_light.png"><img src="docs/screenshots/web_settings_interface_dark.png" alt="Definições · Este navegador" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_general_light.png"><img src="docs/screenshots/web_settings_general_dark.png" alt="Definições · Geral" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_polling_light.png"><img src="docs/screenshots/web_settings_polling_dark.png" alt="Definições · Atualização e limites" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_cache_light.png"><img src="docs/screenshots/web_settings_cache_dark.png" alt="Definições · Leituras e cache" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_quota_light.png"><img src="docs/screenshots/web_settings_quota_dark.png" alt="Definições · Quota" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_sentinel_light.png"><img src="docs/screenshots/web_settings_sentinel_dark.png" alt="Definições · Sentinela" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_surface_light.png"><img src="docs/screenshots/web_settings_surface_dark.png" alt="Definições · Verificações de superfície (A10)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_readiness_light.png"><img src="docs/screenshots/web_settings_readiness_dark.png" alt="Definições · Preparação (A11)" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_paths_light.png"><img src="docs/screenshots/web_settings_paths_dark.png" alt="Definições · Pastas e ficheiros" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_outputs_light.png"><img src="docs/screenshots/web_settings_outputs_dark.png" alt="Definições · Saídas para outras ferramentas" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_ai_light.png"><img src="docs/screenshots/web_settings_ai_dark.png" alt="Definições · IA externa para a sentinela" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_webhook_light.png"><img src="docs/screenshots/web_settings_webhook_dark.png" alt="Definições · Webhook de entrada" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_notify_light.png"><img src="docs/screenshots/web_settings_notify_dark.png" alt="Definições · Notificações" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_analytics_light.png"><img src="docs/screenshots/web_settings_analytics_dark.png" alt="Definições · Análises" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_lint_light.png"><img src="docs/screenshots/web_settings_lint_dark.png" alt="Definições · Linter de workflows" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_console_light.png"><img src="docs/screenshots/web_settings_console_dark.png" alt="Definições · Vista de consola" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_settings_advanced_light.png"><img src="docs/screenshots/web_settings_advanced_dark.png" alt="Definições · Avançado (opcional)" width="92%"></picture></p>

</details>

<details><summary><b>Ferramentas de consola</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_read_report_light.png"><img src="docs/screenshots/console_read_report_dark.png" alt="read_report.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_migrate_state_light.png"><img src="docs/screenshots/console_migrate_state_dark.png" alt="migrate_state.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_plan_light.png"><img src="docs/screenshots/console_plan_dark.png" alt="gha_dispatch_all.py plan" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_lint_light.png"><img src="docs/screenshots/console_lint_dark.png" alt="lint_workflows.py" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/console_tui_light.png"><img src="docs/screenshots/console_tui_dark.png" alt="tui.py" width="92%"></picture></p>

</details>

<details><summary><b>A edição lite</b></summary>

<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_now_light.png"><img src="docs/screenshots/web_lite_now_dark.png" alt="lite · Agora" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_charts_light.png"><img src="docs/screenshots/web_lite_charts_dark.png" alt="lite · Gráficos" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_history_light.png"><img src="docs/screenshots/web_lite_history_dark.png" alt="lite · Histórico" width="92%"></picture></p>
<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/screenshots/web_lite_settings_light.png"><img src="docs/screenshots/web_lite_settings_dark.png" alt="lite · Definições" width="92%"></picture></p>

</details>

Cada imagem segue o tema claro ou escuro da sua página do GitHub.

*Dados de demonstração: os repositórios e nomes das imagens são inventados.*

## Definições

Tudo está em `actions_monitor.json` (criado a partir de `monitor/assets/examples/actions_monitor.example.json`). O separador **Definições** altera apenas uma lista fixa de chaves, validadas, com cópia de segurança antes de cada gravação; os tokens e segredos nunca são mostrados nem escritos nesse ficheiro. Os ecossistemas, os alvos de compilação e os perfis de lote são ficheiros à parte que indica (`ecosystems_file`, `targets_file`, `profiles_file`), com modelos neutros `*.example.json`. Referência completa: [`monitor/docs/SETTINGS_por.md`](monitor/docs/SETTINGS_por.md).

## Saídas para o Grafana e painéis

Tudo desligado por defeito, só local (`127.0.0.1`) e sem token adicional. Ao ativar nas definições obtém `/metrics` (formato Prometheus), `/api/outputs/grafana.json` e `/api/outputs/dashboard.json`, e um painel Grafana importável em [`monitor/docs/grafana`](monitor/docs/grafana). Detalhes: [`monitor/docs/OUTPUTS_por.md`](monitor/docs/OUTPUTS_por.md). O formato de `ci_red.json`: [`monitor/docs/CI_RED_SCHEMA_por.md`](monitor/docs/CI_RED_SCHEMA_por.md).

## Segurança

- **Só este computador** por predefinição: escuta em `127.0.0.1` e recusa outro `Host` ou `Origin`. O modo de rede (desligado) pede um token de acesso em cada pedido; é HTTP sem cifra a menos que acrescente TLS, por isso nunca o exponha à Internet.
- **Nenhum token guardado** por predefinição: usa o seu próprio `gh`. Guardar um token no monitor é opcional e está desligado.
- **Escrita no GitHub**: exatamente os casos de [O que pode escrever no GitHub](#writes). O modo estrito só de leitura recusa-os todos.
- **Modo de equipa** (desligado): início de sessão, funções, bloqueios e auditoria dos acessos ([DEPLOYMENT](monitor/docs/DEPLOYMENT_por.md), [ACCOUNTS](monitor/docs/ACCOUNTS_por.md)).
- **Limites**: os plugins de terceiros são programas em que confia; a ocultação não reconhece todos os segredos; não há cifra dos dados em repouso.

## Testes

Não precisam de rede nem de pacotes adicionais:

```
python -m unittest discover -s monitor/tests
```

## Estrutura do repositório

<p align="center"><img src="images/repository-structure.svg" alt="Estrutura do repositório" width="100%"></p>

```
TOOLS-GITHUB-ACTIONS-MONITOR/
├── monitor/                            o programa
├── docs/                               arquitetura, capturas, roteiro
├── tools/                              imagens, guias e demo
├── deploy/                             imagem, compose, systemd
├── images/                             banner e imagens
├── .github/                            CI e formulários
├── CHANGELOG.md                        mudanças por versão
├── LICENSE NOTICE AUTHORS              licenças e autoria
├── CONTRIBUTING.md SECURITY.md         ajudar, comunicar
├── SUPPORT.md CODE_OF_CONDUCT.md       suporte e conduta
└── monitor/
    ├── MONITOR_GITHUB_ACTIONS.*        os lançadores (duplo clique)
    ├── MONITOR_LITE_GITHUB_ACTIONS.*   a edição lite
    ├── BATCH_GITHUB_ACTIONS.*          o menu das compilações por lotes
    ├── src/                            o pacote importável
    ├── assets/                         exemplos, a página, idiomas
    ├── bin/                            os comandos curtos (read_report, monitor_cli ...)
    ├── tests/                          testes sem rede
    ├── docs/                           guias, inícios rápidos, esquemas, Grafana
    ├── skills/                         as duas skills para IAs
    └── tools/                          scripts de versão e migração
```

## Documentação

- [`monitor/docs/SETTINGS_por.md`](monitor/docs/SETTINGS_por.md): todas as definições
- [`monitor/docs/OUTPUTS_por.md`](monitor/docs/OUTPUTS_por.md): métricas, Grafana e exportações
- [`monitor/docs/CI_RED_SCHEMA_por.md`](monitor/docs/CI_RED_SCHEMA_por.md): o formato de ci_red.json
- [`monitor/docs/CI_RED_BRIDGE_por.md`](monitor/docs/CI_RED_BRIDGE_por.md): levar o ci_red.json para um painel
- [`monitor/docs/WEBHOOK_por.md`](monitor/docs/WEBHOOK_por.md): o webhook de entrada
- [`monitor/docs/CHATOPS_por.md`](monitor/docs/CHATOPS_por.md): comandos de chat só de leitura para Slack e Discord
- [`monitor/docs/SOUNDS_por.md`](monitor/docs/SOUNDS_por.md): um som para cada tipo de evento
- [`monitor/docs/UPDATE_por.md`](monitor/docs/UPDATE_por.md): o atualizador: passar a outra versão e migrar a configuração
- [`monitor/docs/OPS_por.md`](monitor/docs/OPS_por.md): Operar a instalação: cópia de segurança completa, restauro, cópia agendada, purga a pedido, o doctor e os seus códigos de saída, appliance com systemd e Docker
- [`monitor/docs/LITE_por.md`](monitor/docs/LITE_por.md): A edição lite
- [`monitor/docs/COMPLETE_INDIVIDUAL_por.md`](monitor/docs/COMPLETE_INDIVIDUAL_por.md): Edição completa para uma pessoa
- [`monitor/docs/COMPLETE_SERVICE_por.md`](monitor/docs/COMPLETE_SERVICE_por.md): Edição completa como serviço
- [`monitor/docs/COMPLETE_TEAM_por.md`](monitor/docs/COMPLETE_TEAM_por.md): Edição completa para uma equipa
- [`monitor/docs/API_por.md`](monitor/docs/API_por.md): A API para clientes
- [`monitor/docs/API_V1_por.md`](monitor/docs/API_V1_por.md): A API de leitura v1, passo a passo
- [`monitor/docs/ASSISTANT_por.md`](monitor/docs/ASSISTANT_por.md): O assistente: perguntas fixas só de leitura à sua IA
- [`monitor/docs/NOTIFICATIONS_por.md`](monitor/docs/NOTIFICATIONS_por.md): notificações e o contrato dos adaptadores

- [`monitor/docs/SKILLS_por.md`](monitor/docs/SKILLS_por.md): as duas skills para IA, como são feitas e como instalá-las
- [`monitor/docs/SCREENS_por.md`](monitor/docs/SCREENS_por.md): tamanhos, orientação e vários ecrãs
- [`monitor/docs/LESSONS_por.md`](monitor/docs/LESSONS_por.md): o livro de falhas, a biblioteca de lições e o resumo antes de um push
- [`monitor/docs/AI_por.md`](monitor/docs/AI_por.md): o assistente de IA: fornecedores, segurança e ações
- [`monitor/docs/ANALYTICS_por.md`](monitor/docs/ANALYTICS_por.md): análises, leituras condicionais e ligação perdida
- [`monitor/docs/CONSOLE_TOOLS_por.md`](monitor/docs/CONSOLE_TOOLS_por.md): o linter de workflows e a vista de consola
- [`monitor/docs/DEPLOYMENT_por.md`](monitor/docs/DEPLOYMENT_por.md): executá-lo como serviço (a imagem oficial, Compose, systemd), atrás de um proxy, quando o GitHub revoga o acesso, permissões
- [`monitor/docs/LAYOUT_por.md`](monitor/docs/LAYOUT_por.md): as pastas do monitor, a mudança desde a 1.8.1 e o mapa para as IA
- [`monitor/docs/QUICKSTART_pt.txt`](monitor/docs/QUICKSTART_pt.txt): primeiros passos, em oito idiomas
- [`monitor/docs/FIRST_STEPS_por.md`](monitor/docs/FIRST_STEPS_por.md): os seus primeiros cinco minutos
- [`monitor/docs/SENTINEL_por.md`](monitor/docs/SENTINEL_por.md): a sentinela e as suas verificações A1-A13
- [`monitor/docs/COLLAB_por.md`](monitor/docs/COLLAB_por.md): a sentinela Collab, o separador Alertas e os silêncios
- [`monitor/docs/SENTINEL_SECURITY_por.md`](monitor/docs/SENTINEL_SECURITY_por.md): O sentinela de segurança: Dependabot, análise de código, segredos, proteção de ramos, permissões dos fluxos e CODEOWNERS, e o que não conseguiu verificar
- [`monitor/docs/SENTINEL_SUPPLY_por.md`](monitor/docs/SENTINEL_SUPPLY_por.md): O sentinela da cadeia de abastecimento: ações não fixadas, ramos móveis, permissões de fluxo amplas ou em falta e pull_request_target com checkout, e o que não conseguiu ler
- [`monitor/docs/SENTINEL_DELIVERY_por.md`](monitor/docs/SENTINEL_DELIVERY_por.md): O sentinela de entrega: entradas por publicar, etiquetas sem versão, versões sem notas nem ficheiros, versões que não coincidem e fixações atrás de um contrato partilhado, e o que não conseguiu ler
- [`monitor/docs/AUDIT_LOG_por.md`](monitor/docs/AUDIT_LOG_por.md): O registo de ações: quem mudou o quê, a cadeia de hashes, quem o lê e as definições
- [`monitor/docs/HEALTH_por.md`](monitor/docs/HEALTH_por.md): A saúde de um repositório e da equipa: de que é feita, o separador Equipa, as ligações diretas e a API
- [`monitor/docs/REPORT_SCHEDULE_por.md`](monitor/docs/REPORT_SCHEDULE_por.md): Relatórios agendados: a pontuação, o que mudou, os repositórios que precisam de uma pessoa e os alertas abertos em HTML e Markdown, o horário e os ficheiros
- [`monitor/docs/CLI_por.md`](monitor/docs/CLI_por.md): a linha de comandos como cliente do monitor
- [`monitor/docs/CLI_OPERATOR_por.md`](monitor/docs/CLI_OPERATOR_por.md): a linha de comandos para o operador: formatos, watch, completions e códigos de saída
- [`monitor/docs/KIOSK_por.md`](monitor/docs/KIOSK_por.md): o monitor numa TV ou numa parede
- [`monitor/docs/ACCOUNTS_por.md`](monitor/docs/ACCOUNTS_por.md): várias contas, um processo cada
- [`monitor/docs/QUOTAS_por.md`](monitor/docs/QUOTAS_por.md): quotas e planos do GitHub
- [`monitor/docs/MODES_por.md`](monitor/docs/MODES_por.md): modos de trabalho: normal, rápido e turbo
- [`monitor/docs/EXTERNAL_CI_por.md`](monitor/docs/EXTERNAL_CI_por.md): Fontes de CI externas, só de leitura: Buildbot, GitLab CI, Jenkins, Azure Pipelines
- [`monitor/docs/PLUGINS_por.md`](monitor/docs/PLUGINS_por.md): Plugins (desligados por predefinição), os pacotes, o isolamento e ler o token de um cofre de segredos
- [`monitor/docs/POSTURE_por.md`](monitor/docs/POSTURE_por.md): Postura dos repositórios e da organização, só de leitura
- [`monitor/docs/COMPLIANCE_por.md`](monitor/docs/COMPLIANCE_por.md): Conformidade: só leitura estrita, política de rede, relatório, retenção e retenção legal, registo de ações assinado e exportado
- [`monitor/docs/TRAFFIC_por.md`](monitor/docs/TRAFFIC_por.md): Transferências e tráfego
- [`monitor/docs/FOLLOW_por.md`](monitor/docs/FOLLOW_por.md): Execuções em curso, acompanhadas em direto
- [`monitor/docs/ECOSYSTEM_TOOLS_por.md`](monitor/docs/ECOSYSTEM_TOOLS_por.md): As ferramentas à volta do monitor e até onde cada uma é suportada
- [`monitor/docs/EDITIONS_por.md`](monitor/docs/EDITIONS_por.md): Completa e Lite: o que há em cada edição
- [`monitor/docs/COLLABORATION_por.md`](monitor/docs/COLLABORATION_por.md): Vistas de colaboração e ações opcionais no GitHub
- [`monitor/docs/FLEET_APIS_por.md`](monitor/docs/FLEET_APIS_por.md): Frota por papel e grupo, APIs CCTray e de segurança, impressão dos relatórios, sítio de demonstração
- [`monitor/docs/AI_CONNECTION_por.md`](monitor/docs/AI_CONNECTION_por.md): Ligar uma ferramenta de IA: tudo o que o monitor diz, como sinais, no resumo, no endpoint, nas ferramentas MCP e no hook
- [`monitor/docs/AI_SETUP_PROMPT_por.md`](monitor/docs/AI_SETUP_PROMPT_por.md): Configurar o monitor com uma IA: um prompt para colar no teu assistente de IA que o instala, pergunta o que queres e escreve a configuração
- [`monitor/docs/QUOTA_por.md`](monitor/docs/QUOTA_por.md): Mais quota, menos gasto: modo poupança, o painel central, uma GitHub App e como partilhar a quota
- [`monitor/docs/EXTRAS_por.md`](monitor/docs/EXTRAS_por.md): Extras opcionais: o registo do passo falhado e um token só de leitura da GitHub App
- [`monitor/docs/SCORE_por.md`](monitor/docs/SCORE_por.md): A pontuação de uma conta: partes, estados, API, a ficha do cabeçalho, o alerta e as definições
- [`monitor/docs/COMPARE_por.md`](monitor/docs/COMPARE_por.md): Comparar períodos: este período face ao anterior, os números, o filtro de calendário, os estados sem número, a API, o comando e as definições
- [`monitor/docs/STORAGE_por.md`](monitor/docs/STORAGE_por.md): Armazenamento e retenção: ficheiros ou SQLite, cópia de segurança, migração e o que se guarda
- [`monitor/docs/ADVANCED_por.md`](monitor/docs/ADVANCED_por.md): Funções avançadas (todas desligadas por defeito)
- [`monitor/docs/AI_ALERTS_por.md`](monitor/docs/AI_ALERTS_por.md): Avisos para IAs: o feed, o resumo, o hook e o stream
- [`monitor/docs/AUDIT_PACKAGE_por.md`](monitor/docs/AUDIT_PACKAGE_por.md): Pacote para o auditor
- [`monitor/docs/LARGE_ACCOUNTS_por.md`](monitor/docs/LARGE_ACCOUNTS_por.md): Contas grandes: centenas de repositórios
- [`monitor/docs/ORGANIZATIONS_por.md`](monitor/docs/ORGANIZATIONS_por.md): Organizações e contas grandes
- [`monitor/docs/PRODUCTIVITY_por.md`](monitor/docs/PRODUCTIVITY_por.md): o que o monitor poupa: uma estimativa, os seus pressupostos e como a medir

## Contribuir

Leia [CONTRIBUTING.md](CONTRIBUTING.md). Comunique erros e ideias com os formulários de incidências; os problemas de segurança como descrito em [SECURITY.md](SECURITY.md).

## Autoria

Escrito por **JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## Licença

O código é GPL-3.0-or-later; a documentação é CC BY-SA 4.0. Consulte [LICENSE](LICENSE) e [NOTICE](NOTICE).
