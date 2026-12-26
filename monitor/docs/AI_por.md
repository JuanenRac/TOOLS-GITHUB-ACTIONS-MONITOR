<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](AI.md) | [🇪🇸 Español](AI_spa.md) | [🇫🇷 Français](AI_fra.md) | [🇮🇹 Italiano](AI_ita.md) | [🇩🇪 Deutsch](AI_deu.md) | [🇨🇳 简体中文](AI_zho.md) | [🇯🇵 日本語](AI_jpn.md) | **🇵🇹 Português**

# O assistente de IA da sentinela

Opcional e **desligado por predefinição**. Um modelo de linguagem pode resumir o relatório diário, triar alertas, explicar um run falhado, redigir notas de versão e responder a uma pergunta sobre um repositório. Tudo o que escreve é mostrado como proposta por verificar.

## Fornecedores

- `ollama`: um modelo neste computador (só `127.0.0.1`; nada sai do computador).
- `openai-compatible`: qualquer serviço com um endpoint de chat ao estilo OpenAI. Serve também para o Gemini (o seu endpoint compatível com OpenAI) e para a própria OpenAI: defina `base_url`, `model` e o NOME da variável que guarda a chave.
- `anthropic`: a API Messages da Anthropic (`https://api.anthropic.com`, cabeçalhos `x-api-key` e `anthropic-version`). O modelo é você que o escolhe; nenhum vem incorporado.
- `copilot`: `gh copilot` com o seu próprio acesso ao GitHub (sem chave no monitor), só resposta de texto e sem ferramentas. Gasta pedidos premium do seu plano Copilot. Execute `gh copilot` uma vez à mão para instalar a CLI.
- A chave nunca é guardada: define-se o NOME de uma variável de ambiente. Os três fornecedores remotos ENVIAM dados dos seus repositórios a terceiros.


## Os ícones de IA da barra

A barra no canto superior direito mostra dois ícones: o chip é a IA integrada no monitor e as ondas são uma ferramenta de IA externa que lê o monitor. Um distintivo indica o estado sem depender da cor: uma marca de verificação significa ativa, uma barra oblíqua (com o desenho tracejado) inativa e um triângulo um erro (a IA integrada está configurada, mas não responde). Passe o rato para ver o estado exato; clique no ícone, ou prima Enter ou Espaço quando tem o foco, para abrir o seu próprio grupo na secção de IA das definições (o chip leva ao fornecedor e ao modelo, as ondas ao feed lido pelas ferramentas de IA externas; o grupo desloca-se para a vista, pisca e o seu primeiro controlo recebe o foco).

## O que pode ver

- Toda a entrada é limpa: carateres de controlo removidos, segredos ocultados por padrão, comprimento limitado, conteúdo entre delimitadores aleatórios e declarado não fiável. A resposta é cortada e as suas ligações neutralizadas.
- O mesmo limpador único (tokens, chaves, credenciais dentro de endereços, endereços de e-mail, endereços IP, a sua pasta pessoal) serve este assistente, o feed para IAs, os endpoints e o gancho. Funciona por padrões: reduz o risco, não é uma garantia. Uma chamada a um fornecedor nunca segue um redirecionamento (a chave iria para outro endereço) e não usa as variáveis de proxy do ambiente: um servidor deste computador é chamado diretamente e um remoto só passa pelo proxy com `network.use_proxy`.
- No separador Definições escolhe os tipos de evento que pode analisar (`build`, `codeql`, `report`), os repositórios que pode ver (vazio = os que o monitor vigia), o idioma das respostas, o limite diário de chamadas e os limites de tamanho. Um botão testa a ligação e a página mostra as chamadas de hoje.


## Propor e executar ações

- Nível 3 (`ai.actions.enabled`): um comando da resposta só é mantido se corresponder à LISTA FECHADA: `gh run rerun N --failed`, `gh run rerun N`, `gh issue close N` e `act -W FICHEIRO -j JOB` (este último só é mostrado). O comando mostrado é reconstruído a partir das peças verificadas, nunca copiado do modelo; o repositório e o número do run ou issue têm de ser já vigiados pelo monitor.
- Nível 4 (`ai.actions.execute`, interruptor próprio, desligado): cada proposta tem um botão de confirmar; uma janela mostra o comando inteiro e nada corre até aceitar. Corre com o seu próprio `gh`, sem shell, no máximo `ai.actions.max_per_hour` por hora, cada tentativa vai para o registo local mostrado pela página, e após duas falhas seguidas as ações ficam bloqueadas até as desbloquear.
- Fora da lista, de propósito: apagar ramos, fechar ou fundir pull requests, qualquer coisa sobre segredos ou definições.

## Modelos do fornecedor

O nome do modelo é texto livre, mas o monitor pode ler a lista de modelos do fornecedor e verificar o nome com ela. Os modelos e as versões mudam com frequência, por isso o monitor não traz nenhuma lista de modelos: os exemplos das predefinições podem estar desatualizados.

- **A lista.** Definições, separador *IA externa*, bloco *Modelos e dados por modelo*: *Carregar os modelos do fornecedor* lê a lista (`/models` de um servidor ao estilo OpenAI, a lista equivalente da API da Anthropic, `/api/tags` do Ollama) com um pedido só de leitura. A chave vai num cabeçalho, é lida da sua variável de ambiente e nunca é guardada. Procure na lista e escolha um modelo com *Usar este modelo*. A lista é guardada e limitada por `ai.catalog.ttl_minutes` e `ai.catalog.max_requests_per_day`. Com `ai.catalog.enabled` ligado (desligado por predefinição) o monitor também avisa quando o modelo configurado deixa de aparecer na lista (retirado ou renomeado); desligado, só você desencadeia a leitura.
- **Dados por modelo.** A janela de contexto, o preço de entrada e de saída por milhão de tokens e se aceita ferramentas só são preenchidos com o que o fornecedor devolve; o que não diz fica *desconhecido* (nunca se inventa um valor). Pode escrever os seus próprios valores; os seus prevalecem. Com `ai.catalog.fit_context` ligado (desligado por predefinição) o limite de entrada é ajustado à janela de contexto quando esta é conhecida.
- **Testar um modelo.** *Testar este modelo* ou `monitor_cli.py ai test --provider NOME --model NOME` pergunta ao modelo sobre uma falha SINTÉTICA (nunca dados dos seus repositórios) e mostra a latência, os tokens, o custo estimado e uma resposta de exemplo. Conta como uma chamada do limite diário e o resultado («testado», com a data local) fica na tabela.
- **Comandos.** `monitor_cli.py ai models [--refresh]` mostra os modelos e os dados; `ai doctor` explica porque é que uma IA não responde (variável da chave por definir, modelo desconhecido, quota, rede) e nunca imprime uma chave.
- **Rotas.** `GET /api/ai/models` (a lista guardada, a verificação e a tabela; só leitura) e, apenas a partir deste computador, `POST /api/ai/models/refresh`, `POST /api/ai/models/test`, `POST /api/ai/models/data` e `POST /api/ai/doctor`.

## IAs compatíveis

Serviços alojados e servidores locais cujo protocolo o monitor já fala (`openai-compatible`, `anthropic` ou `ollama`). A lista é uma tabela neutra, não uma recomendação: nenhuma está ativa por predefinição, a chave é lida SEMPRE de uma variável de ambiente cujo nome indica (nunca escrita numa definição, nem num registo, num relatório ou na API) e a predefinição só preenche o endereço, o nome dessa variável e um modelo de exemplo (editável; nada é descarregado e não se incluem pesos de modelos). Nas definições de IA escolha uma predefinição, prima o botão de preencher, reveja, guarde e prima «Testar ligação». A lista são dados (`ai_presets.json`) servidos só de leitura em `GET /api/ai/presets`.

| Nome | Tipo | Fornecedor | Endereço | Variável da chave | Modelos de exemplo | Privacidade | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OpenAI | alojado | `openai-compatible` | `https://api.openai.com/v1` | `OPENAI_API_KEY` | `gpt-4o-mini`, `gpt-4.1-mini` | enviado pela internet | endereço lido na documentação pública; compatível por protocolo, não testado com esta ferramenta |
| Anthropic | alojado | `anthropic` | `endereço predefinido` | `ANTHROPIC_API_KEY` | — | enviado pela internet | compatível por protocolo, não testado com esta ferramenta |
| Google Gemini | alojado | `openai-compatible` | `https://generativelanguage.googleapis.com/v1beta/openai` | `GEMINI_API_KEY` | `gemini-2.5-flash` | enviado pela internet | endereço lido na documentação pública; compatível por protocolo, não testado com esta ferramenta |
| xAI Grok | alojado | `openai-compatible` | `https://api.x.ai/v1` | `XAI_API_KEY` | `grok-4.7` | enviado pela internet | endereço lido na documentação pública; compatível por protocolo, não testado com esta ferramenta |
| Mistral | alojado | `openai-compatible` | `https://api.mistral.ai/v1` | `MISTRAL_API_KEY` | `mistral-small-latest` | enviado pela internet | endereço lido na documentação pública; compatível por protocolo, não testado com esta ferramenta |
| DeepSeek | alojado | `openai-compatible` | `https://api.deepseek.com` | `DEEPSEEK_API_KEY` | `deepseek-flash` | enviado pela internet | endereço lido na documentação pública; compatível por protocolo, não testado com esta ferramenta |
| Groq | alojado | `openai-compatible` | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` | `llama-3.3-70b-versatile` | enviado pela internet | endereço lido na documentação pública; compatível por protocolo, não testado com esta ferramenta |
| OpenRouter | alojado | `openai-compatible` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | `meta-llama/llama-3.3-70b-instruct` | enviado pela internet | endereço lido na documentação pública; compatível por protocolo, não testado com esta ferramenta |
| Together AI | alojado | `openai-compatible` | `https://api.together.ai/v1` | `TOGETHER_API_KEY` | `meta-llama/Llama-3.3-70B-Instruct-Turbo` | enviado pela internet | endereço lido na documentação pública; compatível por protocolo, não testado com esta ferramenta |
| Fireworks AI | alojado | `openai-compatible` | `https://api.fireworks.ai/inference/v1` | `FIREWORKS_API_KEY` | `accounts/fireworks/models/llama-v3p1-8b-instruct` | enviado pela internet | endereço lido na documentação pública; compatível por protocolo, não testado com esta ferramenta |
| Perplexity | alojado | `openai-compatible` | `https://api.perplexity.ai` | `PERPLEXITY_API_KEY` | `sonar` | enviado pela internet | endereço lido na documentação pública; compatível por protocolo, não testado com esta ferramenta |
| Cohere | alojado | `openai-compatible` | `https://api.cohere.ai/compatibility/v1` | `COHERE_API_KEY` | `command-a-03-2025` | enviado pela internet | endereço lido na documentação pública; compatível por protocolo, não testado com esta ferramenta |
| Ollama | local | `ollama` | `http://127.0.0.1:11434` | nenhuma (servidor local) | `llama3.2`, `mistral`, `qwen2.5`, `deepseek-r1` | fica neste computador | compatível por protocolo, não testado com esta ferramenta |
| LM Studio | local | `openai-compatible` | `http://127.0.0.1:1234/v1` | nenhuma (servidor local) | `llama-3.2-3b-instruct`, `qwen2.5-7b-instruct`, `gemma-3-4b-it`, `phi-4` | fica neste computador | compatível por protocolo, não testado com esta ferramenta |
| llama.cpp server | local | `openai-compatible` | `http://127.0.0.1:8080/v1` | nenhuma (servidor local) | `llama-3.2-3b-instruct`, `mistral-7b-instruct`, `qwen2.5-7b-instruct` | fica neste computador | compatível por protocolo, não testado com esta ferramenta |
| vLLM | local | `openai-compatible` | `http://127.0.0.1:8000/v1` | nenhuma (servidor local) | `meta-llama/Llama-3.2-3B-Instruct`, `Qwen/Qwen2.5-7B-Instruct`, `mistralai/Mistral-7B-Instruct-v0.3` | fica neste computador | compatível por protocolo, não testado com esta ferramenta |
| LocalAI | local | `openai-compatible` | `http://127.0.0.1:8081/v1` | nenhuma (servidor local) | `llama-3.2-3b-instruct`, `mixtral-8x7b-instruct`, `phi-4` | fica neste computador | compatível por protocolo, não testado com esta ferramenta |
| Jan | local | `openai-compatible` | `http://127.0.0.1:1337/v1` | nenhuma (servidor local) | `llama3.2-3b-instruct`, `qwen2.5-7b-instruct`, `gemma-3-4b-it` | fica neste computador | compatível por protocolo, não testado com esta ferramenta |

## Resposta antes do raciocínio

`ai.answer_first` (desligado). Os modelos que escrevem um bloco `<think>` já não o põem à frente: primeiro a resposta, depois o raciocínio abreviado a 600 caracteres. O veredicto de um alerta CodeQL lê-se só da primeira linha. O `finding_id` de uma resposta (`ai1:...`) nasce da pergunta e dos dados limpos; um modelo não o pode inventar.

## Análise automática das novas falhas

Desligada de origem (`ai.auto.enabled`, Definições, separador *IA externa*). Precisa de um fornecedor, `build` em `ai.events` e do canal de alertas (`ai_alerts.enabled`). Depois de um ciclo, cada alerta aberto, real, de uma execução e surgido desde que a ligou é analisado uma vez; o que já estava em falha não é tocado. No máximo `ai.auto.max_per_cycle` (3) por ciclo, `ai.auto.daily_limit` (100) por dia, `ai.auto.repo_daily_limit` (10) por repositório e `ai.auto.daily_cost_limit` (0,5) de custo estimado; estas chamadas não são retiradas de `ai.daily_limit`, que a 0 continua a parar tudo, e `ai.cost_limit_daily` também se aplica.

A resposta tem cinco partes: causa, ficheiro ou passo, o que fazer, confiança (alta, média, desconhecida) e uma linha copiada do registo. O monitor procura essa linha no que enviou; sem ela a resposta é marcada *sem prova*. É uma proposta: nada é executado, fundido, fechado ou escrito. Ao lado de cada resposta fica o que o monitor diz sem qualquer modelo, para comparar.

A mesma falha (passo e linhas de erro, sem horas, commits, números ou pastas) é perguntada uma vez, e os alertas que a partilham são listados juntos. Vota *útil* ou *não útil*; a partir de 10 votos, abaixo de `ai.auto.min_useful_percent` (60) para até apagar os votos. Com `ai.auto.propose_lessons` é proposta uma lição quando um commit posterior deixa o fluxo verde, escrita apenas se a aprovar (`lessons.allow_write`).

Uma execução a pedido: `monitor_cli.py ai explain --repo NOME --run ID`, ou a ferramenta MCP `ai_explain`. A página lê `GET /api/triage`. As outras rotas são `POST /api/triage/vote`, `POST /api/triage/lesson` e `POST /api/triage/explain`.

O que é enviado: o repositório, o fluxo, o ramo e o passo, até `ai.auto.history` (5) falhas anteriores desse repositório e um excerto do registo falhado (as linhas que dizem o que falhou e depois o fim), dentro de `ai.max_input_chars`. Passa pelo mesmo filtro e delimitadores de qualquer pergunta e é um dado, nunca uma instrução.

## O consultor: ajuda em cada resultado da Sentinela

Desativado por predefinição (`ai.advisor.enabled`, Definições, separador *IA externa*). Os separadores da Sentinela passam a mostrar uma caixa com todos os resultados agrupados (o mesmo problema em trinta repositórios é um só), ordenados em *já*, *em breve* ou *pode esperar*, com o que fazer. São regras a fazê-lo, sem modelo e sem chamadas a mais ao GitHub. Abrange alertas de segurança, consumo e risco do Actions (picos, execuções muito frequentes, orçamentos, Actions ativo sem uso), builds presos, releases e assinaturas à espera, pull requests parados, fluxos lentos ou intermitentes, higiene e a saúde do próprio monitor.

O modelo só é consultado quando prime *Perguntar à IA* num grupo, ou sozinho com `ai.advisor.auto` (no máximo 2 grupos *já* por ciclo). A resposta diz quando, porquê e o que fazer (na segurança, também se o resultado é provavelmente real). `ai.advisor.digest` escreve uma vez por dia o que aconteceu, o que precisa de si e o que pode esperar. As respostas urgentes e o resumo chegam também ao `ALERTS_BRIEF.md`.

`ai.advisor.panels_off` exclui painéis (a1, a3, a4, a5, a6, a7, a9, a10, a11, a12, a13, collab, security, delivery, supply, monitor). Limites: `ai.advisor.daily_limit` (20), `ai.advisor.panel_daily_limit` (5), `ai.advisor.daily_cost_limit` (0,2) e `ai.advisor.share_percent` (50): quando as chamadas ou o custo do dia atingem essa parte de `ai.daily_limit` ou `ai.cost_limit_daily`, o consultor para, dando prioridade às execuções a vermelho e às suas perguntas. Os mesmos resultados não voltam a ser perguntados durante uma semana; abaixo de `ai.advisor.min_useful_percent` (60) de votos úteis deixa de perguntar sozinho.

Só lê e propõe: nada é descartado, fechado ou alterado. O que é enviado passa pelo mesmo filtro e delimitadores de qualquer pergunta. API: `GET /api/advisor`, `POST /api/advisor/ask`, `POST /api/advisor/vote`, `POST /api/advisor/digest`.

Além disso: com `ai.auto.changes` (ativo) a análise de uma execução a vermelho recebe os títulos de commits e nomes de ficheiros desde a última execução verde. Por MCP, `ai_explain` gasta uma chamada e precisa de `mcp_server.py --allow-ai`.

## O painel da IA

Desligado por predefinição (`ai.panel.enabled`). O separador **IA** (endereço `#ai`) guarda então o que a IA do monitor vai dizendo: as análises de novas execuções a vermelho, os conselhos sobre os avisos das sentinelas, os resumos do dia e as respostas a mensagens, o mais recente primeiro, sem segredos, num ficheiro da pasta de dados limitado por `ai.panel.history` (100) e `ai.panel.keep_days` (7). Mostra o que se gastou hoje face a cada limite. A caixa para escrever usa a conversa livre (`ai.chat.enabled`): a resposta pode deixar uma proposta, que como sempre é decidida por uma pessoa no separador Alertas. O painel não chama nenhum modelo por si. API: `GET /api/aipanel`, `POST /api/aipanel/clear`.

`ai.panel.wall` (desligado) mostra-o no ecrã de parede `/screen/ai`, e `ai.panel.wall_write` (desligado) acrescenta aí uma caixa para enviar mensagens (`POST /api/screens/ai`). **Ligado, qualquer pessoa diante desse ecrã pode escrever e gastar chamadas à IA.** Tem um limite próprio, `ai.panel.wall_daily_limit` (10 chamadas por dia), dentro de `ai.daily_limit` e do limite de custo. O que se escreve na parede é tratado como dados de uma pessoa desconhecida: o modelo só lê uma imagem anonimizada (um repositório oculto é private-N, com números e sem texto), só pode ler, uma proposta nascida aí precisa sempre da aprovação de uma pessoa no computador e a partir da parede não se aprova nada.

Os nomes dos repositórios na parede seguem `screens.show_repo_names`. Um texto da IA é texto livre, por isso não é reescrito: o que foi alimentado por um repositório oculto (ou pela conta inteira enquanto houver algum), ou que nomeie um, não é mostrado lá. O ecrã não faz parte da parede rotativa.
