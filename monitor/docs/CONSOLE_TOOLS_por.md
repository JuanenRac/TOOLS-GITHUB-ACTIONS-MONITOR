<!--
  Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
  GPL-3.0-or-later - see LICENSE
-->

[🇺🇸 English](CONSOLE_TOOLS.md) | [🇪🇸 Español](CONSOLE_TOOLS_spa.md) | [🇫🇷 Français](CONSOLE_TOOLS_fra.md) | [🇮🇹 Italiano](CONSOLE_TOOLS_ita.md) | [🇩🇪 Deutsch](CONSOLE_TOOLS_deu.md) | [🇨🇳 简体中文](CONSOLE_TOOLS_zho.md) | [🇯🇵 日本語](CONSOLE_TOOLS_jpn.md) | **🇵🇹 Português**

# Ferramentas de consola: linter de workflows e vista de consola

Duas ferramentas de linha de comandos, opcionais. O monitor em si não precisa de nenhum pacote; a vista de consola usa o Rich quando a pede.

## O linter de workflows: `bin/lint_workflows.py`

- `py -3 bin/lint_workflows.py [CAMINHO ...] [--json] [--fail-on info|warn|bad]` verifica `.github/workflows/*.yml` antes do push. Sem caminho olha para a pasta atual. Só abre ficheiros. `--remote PROPRIETÁRIO/REPO` (repetível) lê os ficheiros de workflow de um repositório a partir do GitHub com `gh`, sem clone, e diz porquê quando não consegue (SSO não autorizado, sem acesso).
- `--remote OWNER/REPO --anon` lê um repositório PÚBLICO (de um terceiro, por exemplo) sem qualquer credencial, quando `lint.anonymous_public` está ativada (desativada por defeito): a listagem da pasta de workflows é um pedido anónimo e cada ficheiro vem de `raw.githubusercontent.com`, que não gasta nada da quota do teu token. Um ficheiro que não mudou não é lido de novo, um ficheiro com mais de 256 KiB é saltado, um repositório privado ou inexistente diz «não encontrado» (nunca «limpo») e um monitor isolado da rede nunca lê. Nunca se envia um cabeçalho com um segredo.
- Regras (cada uma pode ser desligada e ter outra gravidade no separador Definições, subseparador Linter de workflows): `unpinned_uses` (uma ação não fixada a um SHA de commit completo), `permissions` (sem bloco `permissions:`, ou `write-all`), `secrets_in_clear` (o que parece um token ou chave escrito no ficheiro), `injection` (texto de terceiros colado num script `run:`) e `pr_target` (`pull_request_target` com obtenção do código do pull request).
- Regras opcionais, desativadas até as ativar: `no_timeout` (um job sem `timeout-minutes`), `secrets_inherit` (`secrets: inherit` na chamada de um workflow reutilizável), `own_action_main` (uma ação da sua própria conta que segue `@main`) e `permissions_top` (sem bloco `permissions:` no topo do ficheiro embora os jobs tenham o seu). `unpinned_uses` diz se a ação é sua ou de um terceiro (`lint.own_owners`), e `lint.unpinned_own` pode baixar ou ocultar as suas.
- Cada resultado traz a regra, a categoria, o intervalo de linhas e as colunas, a gravidade e, à parte, a confiança, o que foi encontrado e o que se espera, um excerto curto (vazio se a linha puder conter um segredo) e uma impressão digital que resiste a alterações noutros pontos do ficheiro. `--json` dá tudo; `--details` mostra-o, com a forma de corrigir a regra, por baixo de cada resultado. O que o ficheiro diz (o detalhe, o tipo, o nome) é mostrado em segurança em cada formato: o texto e o modelo escrevem como `\uXXXX` os carateres de controlo, invisíveis ou que mudam a direção, o JSON escreve-os como escapes e a anotação do GitHub nunca o leva. `--details` termina com a página que explica a regra, para que uma pessoa verifique a afirmação por si; `{link}` dá-a a um modelo e a anotação termina com ela.
- A regra informativa `archived_action` (desativada até a ativar; precisa do GitHub): lista as ações e fluxos reutilizáveis do GitHub que os ficheiros usam cujo repositório está **arquivado** e, com `lint.maintenance.inactive` ativado, os que não recebem alterações há `lint.maintenance.inactive_years` anos (2 por predefinição). Consulta o GitHub uma vez por ação (`--check-actions` e `--inactive-years N` fazem-no na linha de comandos; o monitor lê com a sua própria quota, no máximo `lint.maintenance.max_calls_per_tick` ações por análise, e guarda cada resposta durante `lint.maintenance.refresh_seconds`). Apenas informa: é sempre de nível de informação, nunca faz falhar `--fail-on` nem altera o código de saída. Se não for possível chegar ao GitHub, as ações não são avaliadas, não se avisa sobre elas e a saída diz quantas não se conseguiram ler.
- O código de saída é 1 quando uma deteção atinge `--fail-on` (predefinição `bad`), por isso serve de hook antes do push. Quando o monitor vê os seus clones, acrescenta também uma linha ao relatório diário. Com `--remote`, o código de saída é 2 quando um repositório não pôde ser lido (não existe ou não é visível para o token, SSO não autorizado, sem rede) ou o seu nome não é `OWNER/REPO`: um repositório que não foi lido nunca é dado como limpo. O mesmo vale para uma pasta ou ficheiro indicado que não exista, e para um ficheiro de workflow que não possa ser lido: é nomeado na saída de erros, os outros são verificados na mesma e o código de saída é 2.
- Política como código (`lint.policy.enabled`, desligado por predefinição): o monitor aplica `config/lint_policy.json` da sua própria pasta, nunca um ficheiro do repositório analisado: gravidade e ativação por regra, alterações para os repositórios que correspondem a um padrão e isenções com o respetivo motivo. Um ficheiro com qualquer erro não é aplicado de todo e o painel do linter diz porquê. Exemplo: `monitor/assets/examples/lint_policy.example.json`.
- Um valor que parece um segredo é classificado sem nunca ser impresso nem guardado: um formato de token conhecido ou uma cadeia longa de alta entropia é grave (`bad`), um enchimento legível como `placeholder`, `dummy`, `changeme` ou `ci` é só informação, todo o resto é um aviso, e `${{ secrets.X }}`, `${X}` ou um valor vazio não é deteção. Para silenciar uma deteção escreva um comentário na sua linha ou na anterior: `# monitor-lint: ignore secrets_in_clear porque é um enchimento para docker compose config` (um nome de regra ou `all`); ou liste padrões `repositório:ficheiro:regra`, com `*`, na definição `lint.ignore`.


## A vista de consola: `bin/tui.py`

- `pip install rich` e depois `py -3 bin/tui.py [--port 8765] [--refresh 5] [--once] [--theme dark|light]`. Desenha uma grelha em direto com o que está a correr, os workflows vermelhos, a fila de assinatura e o relatório, lidos do monitor em execução em `127.0.0.1` (não gasta quota do GitHub).
- É só de leitura: nenhuma tecla volta a executar, fecha ou escreve nada. Sem o Rich diz como o instalar e sai com o código 3; o monitor e os seus testes nunca precisam do Rich.
- A aplicação interativa de terminal `bin/tui_textual.py` (`pip install textual`; acrescente `--lite` para a edição lite) edita no separador Definições as definições simples dos grupos que lista, as **listas** (itens separados por vírgulas: `a, b, c`) e os **mapas de números** (`name=3, other=5`); o servidor volta a verificar cada valor, e as opções de segurança só se alteram na página.

## Regras de ataque do linter de workflows

Regras opcionais sobre ataques reais, todas desligadas até as ligar no separador Definições (subseparador do linter de workflows) ou com `lint.rules.<rule>.enabled`. Só leem o texto dos ficheiros de workflow: não chamam nada nem escrevem nada. Ligue as que lhe interessam e silencie um resultado concreto com `# monitor-lint: ignore <rule>`.

`--use-settings`: aplica as definições de lint de actions_monitor.json (regras opcionais, listas, exclusões); sem ela o comando usa as predefinições.

`--log FILE`: lê o registo de uma execução (um ficheiro, ou - para a entrada padrão) com as regras que leem registos; precisa de --use-settings e da regra ativada; repita para vários registos

`--ledger FILE`: ficheiro onde se guardam os commits das etiquetas e ramos vistos nos registos (a regra mutable_ref_moved precisa dele); substitui lint.ledger_file

`--oidc-inventory`: lista, em JSON, os trabalhos dos workflows que obtêm credenciais da nuvem por OIDC, com o sujeito que a política de confiança tem de aceitar (nada é verificado nem perguntado)

`--make-lock PATH`: imprime o ficheiro de bloqueio (.github/workflows.lock.json) dos workflows em CAMINHO: o commit de cada ação vem da sua referência, dos registos dados com --log ou, com --resolve, do GitHub

`--resolve`: com --make-lock, pergunta ao GitHub o commit e o número do repositório das referências que mais nada resolve (dentro do limite de chamadas; nunca num computador isolado)

- `hidden_unicode` (`lint.rules.hidden_unicode.enabled`): caracteres invisíveis ou bidirecionais no ficheiro. Apague-os: o ficheiro tem de se ler da mesma forma para uma pessoa e para o executor.
- `self_hosted_fork` (`lint.rules.self_hosted_fork.enabled`): um executor auto-alojado executa pull requests de forks. Use um executor do GitHub para os pull requests, ou exija aprovação e use executores descartáveis.
- `cache_poisoning` (`lint.rules.cache_poisoning.enabled`): uma chave de cache usa texto controlado por um fork. Forme a chave com os ficheiros de bloqueio e o sistema, nunca com o ramo ou o título de um pull request.
- `fork_artifact` (`lint.rules.fork_artifact.enabled`): um artefacto de outra execução é usado com privilégios. Trate-o como não fiável: descomprima-o à parte, verifique o conteúdo e nunca o execute.
- `unsafe_pr_checkout` (`lint.rules.unsafe_pr_checkout.enabled`): allow-unsafe-pr-checkout deixa entrar código de um pull request. Remova-o, ou mova o trabalho para uma execução de pull_request sem segredos.
- `bot_condition` (`lint.rules.bot_condition.enabled`): uma condição confia no nome de um bot. Verifique quem abriu o pull request (user.login) e o evento, não o último ator.
- `input_injection` (`lint.rules.input_injection.enabled`): uma entrada da execução é colada num script. Passe o valor por env: e coloque a variável entre aspas no script.
- `env_file_write` (`lint.rules.env_file_write.enabled`): um script escreve dados de fora em GITHUB_ENV ou GITHUB_PATH. Valide o valor antes de o escrever, ou use uma saída do passo.
- `agent_surface` (`lint.rules.agent_surface.enabled`): um agente de IA ou as suas definições podem ser conduzidos de fora. Dê aos agentes apenas texto fiável e nunca escreva as definições deles a partir de um workflow.
- `checkout_credentials` (`lint.rules.checkout_credentials.enabled`): o checkout deixa o token na pasta do repositório. Defina persist-credentials: false, a não ser que um passo posterior tenha de fazer push.
- `static_cloud_key` (`lint.rules.static_cloud_key.enabled`): uma chave de nuvem de longa duração em vez de OpenID Connect. Use role-to-assume com id-token: write e apague a chave guardada.
- `github_app_scope` (`lint.rules.github_app_scope.enabled`): um token de GitHub App com todas as permissões ou nunca revogado. Peça apenas as permissões necessárias (permission-*) e deixe o token ser revogado.
- `secret_in_command` (`lint.rules.secret_in_command.enabled`): um segredo é colado num comando. Passe-o por env: ou pela entrada padrão, nunca como texto do comando.
- `secret_build_arg` (`lint.rules.secret_build_arg.enabled`): um segredo vai num argumento de compilação de uma imagem. Os argumentos ficam na imagem: use segredos de compilação.
- `context_dump` (`lint.rules.context_dump.enabled`): são despejados todos os segredos ou um contexto inteiro. Indique apenas o segredo de que precisa e nunca serialize um contexto.
- `debug_access` (`lint.rules.debug_access.enabled`): fica aberta uma sessão de depuração ou uma consola remota. Retire o passo ou a variável de depuração depois de encontrar a falha.
- `publish_job` (`lint.rules.publish_job.enabled`): um trabalho publica sem ambiente protegido, ou compila no mesmo trabalho. Dê um ambiente ao trabalho que publica e compile num trabalho sem segredos.
- `pipe_to_shell` (`lint.rules.pipe_to_shell.enabled`): uma descarga é executada diretamente numa shell. Descarregue para um ficheiro, verifique o hash ou a assinatura e só depois execute-o.
- `unpinned_image` (`lint.rules.unpinned_image.enabled`): uma imagem de contentor não fixada por digest. Escreva a imagem como nome@sha256:... para que uma etiqueta movida não a altere.
- `unlocked_install` (`lint.rules.unlocked_install.enabled`): uma instalação que não segue um ficheiro de bloqueio. Instale a partir do ficheiro de bloqueio, fixe as dependências num commit e ignore os scripts de instalação.
- `masked_failure` (`lint.rules.masked_failure.enabled`): uma falha fica escondida e a execução continua verde. Retire continue-on-error ou || true, ou verifique o resultado num passo posterior.
- `write_unused` (`lint.rules.write_unused.enabled`): um trabalho pede acesso de escrita e os seus passos só leem. Dê ao trabalho apenas leitura ou mova o passo que escreve.
- `static_publish_credential` (`lint.rules.static_publish_credential.enabled`): um pacote é publicado com uma credencial guardada. Use a publicação fidedigna com id-token: write e elimine a credencial.
- `unmasked_secret` (`lint.rules.unmasked_secret.enabled`): um segredo é lido campo a campo e as suas partes não ficam mascaradas. Guarde cada valor como um segredo próprio ou mascare-o antes de o usar.
- `obfuscated_code` (`lint.rules.obfuscated_code.enabled`): um texto codificado é descodificado e executado. Mantenha o script legível no repositório e execute esse ficheiro.
- `with_injection` (`lint.rules.with_injection.enabled`): texto de fora é colado numa entrada que a ação executa. Passe o valor por env: e coloque a variável entre aspas.
- `privilege_escalation` (`lint.rules.privilege_escalation.enabled`): um passo abre na máquina mais acesso do que precisa. Evite --privileged, o socket do Docker, o modo 777 e sudo sem palavra-passe.
- `secret_egress` (`lint.rules.secret_egress.enabled`): um passo com um segredo envia dados para outro anfitrião. Confirme que o anfitrião é o esperado; não entregue segredos a esses passos.
- `fork_code_with_secrets` (`lint.rules.fork_code_with_secrets.enabled`): uma execução com privilégios obtém um pull request num trabalho com segredos. Separe o trabalho: compile sem segredos e use-os noutro trabalho.
- `moving_pr_ref` (`lint.rules.moving_pr_ref.enabled`): o checkout segue uma referência de pull request que pode mudar após a aprovação. Obtenha o SHA exato do commit revisto.
- `no_concurrency` (`lint.rules.no_concurrency.enabled`): um workflow que publica não tem grupo de concorrência. Acrescente um grupo de concorrência para que duas publicações não se sobreponham.
- `deprecated_runner_syntax` (`lint.rules.deprecated_runner_syntax.enabled`): é usado um comando de workflow removido ou inseguro. Escreva em GITHUB_OUTPUT, GITHUB_STATE, GITHUB_ENV ou GITHUB_PATH.
- `adhoc_install` (`lint.rules.adhoc_install.enabled`): um pacote é instalado pelo nome, sem versão nem manifesto. Declare-o num manifesto com a versão bloqueada ou fixe a versão.
- `tainted_output` (`lint.rules.tainted_output.enabled`): um script usa uma saída que leva texto de fora. Passe a saída por env: e coloque a variável entre aspas.
- `build_of_fork_code` (`lint.rules.build_of_fork_code.enabled`): o código de um pull request é compilado ou executado com privilégios. Compile-o numa execução pull_request, que não tem segredos.
- `mutable_remote_code` (`lint.rules.mutable_remote_code.enabled`): um script lê um ficheiro de um ramo ou da última versão publicada. Use o URL de um commit ou de uma versão e verifique o resumo.
- `unsigned_release` (`lint.rules.unsigned_release.enabled`): uma versão é publicada sem assinatura nem atestação. Assine os ficheiros ou acrescente uma atestação de compilação.
- `app_key_in_pr` (`lint.rules.app_key_in_pr.enabled`): a chave privada de uma GitHub App está ao alcance de uma execução de pull request. Guarde a chave num ambiente protegido a que os pull requests não cheguem.
- `sha_without_version` (`lint.rules.sha_without_version.enabled`): uma ação está fixada num commit sem nota de versão. Acrescente a versão como comentário depois do SHA do commit.
- `broad_trigger` (`lint.rules.broad_trigger.enabled`): o acionador arranca com mais eventos do que precisa. Limite-o com branches ou types.
- `unknown_needs` (`lint.rules.unknown_needs.enabled`): um trabalho espera ou lê um trabalho que não existe. Indique em needs um trabalho existente e acrescente lá cada trabalho lido.
- `unknown_step_ref` (`lint.rules.unknown_step_ref.enabled`): uma expressão lê um passo que não está no trabalho. Dê esse id ao passo ou corrija o nome na expressão.
- `duplicate_step_id` (`lint.rules.duplicate_step_id.enabled`): dois passos de um trabalho têm o mesmo id. Dê a cada passo o seu próprio id.
- `invalid_cron` (`lint.rules.invalid_cron.enabled`): um agendamento que o GitHub não consegue cumprir tal como está escrito. Use cinco campos válidos e deixe pelo menos cinco minutos entre execuções.
- `outdated_action` (`lint.rules.outdated_action.enabled`): uma ação popular numa versão que usa um Node descontinuado. Passe para uma versão principal atual da ação.
- `typosquat_action` (`lint.rules.typosquat_action.enabled`): o proprietário ou o nome da ação difere numa letra de um conhecido. Verifique o proprietário e o nome letra a letra antes de confiar.
- `forbidden_action` (`lint.rules.forbidden_action.enabled`): uma ação que as suas listas não permitem. Use uma ação permitida ou acrescente-a a lint.actions.allowed depois de a rever. (`lint.actions.allowed`, `lint.actions.forbidden`)
- `cache_write_privileged` (`lint.rules.cache_write_privileged.enabled`): uma execução com privilégios ou de publicação escreve na cache. Aí leia apenas a cache (cache-mode: read ou lookup-only: true) ou não a use.
- `unnamed_definition` (`lint.rules.unnamed_definition.enabled`): um workflow ou uma tarefa sem nome. Dê-lhe um nome que diga o que faz.
- `dynamic_vars` (`lint.rules.dynamic_vars.enabled`): o nome de uma variável é construído em execução. Indique cada variável lida pelo nome em vez de indexar vars.
- `escalation_pair` (`lint.rules.escalation_pair.enabled`): um evento que estranhos iniciam, com acesso de escrita e um segredo guardado ao mesmo tempo. Separe: a parte aberta sem segredos nem escrita, a privilegiada atrás de uma aprovação.
- `dependabot_exec` (`lint.rules.dependabot_exec.enabled`): o Dependabot pode executar código dos pacotes que atualiza. Defina insecure-external-code-execution como deny.
- `repo_jacking` (`lint.rules.repo_jacking.enabled`): o proprietário da ação já não existe ou o repositório mudou de nome. Verifique quem responde hoje por esse nome e fixe o repositório verdadeiro num commit.
- `ref_version_mismatch` (`lint.rules.ref_version_mismatch.enabled`): o commit fixado não é a versão indicada no comentário. Fixe o commit dessa etiqueta ou corrija o comentário.
- `impostor_commit` (`lint.rules.impostor_commit.enabled`): o commit fixado não está numa etiqueta, ponta de ramo ou no ramo principal. Pode existir apenas num fork: fixe o commit de uma etiqueta publicada.
- `false_green` (`lint.rules.false_green.enabled`): um verde que pode mentir: um comando, uma opção ou um trabalho final que ignora a falha. Deixe a falha chegar ao resultado do passo ou leia o resultado dos trabalhos de que depende.
- `artifact_retention` (`lint.rules.artifact_retention.enabled`): um workflow que publica guarda os artefactos pelo tempo predefinido. Defina retention-days em cada artefacto enviado.
- `image_registry` (`lint.rules.image_registry.enabled`): um workflow que publica usa um registo de imagens não permitido. Use um registo permitido ou acrescente este a lint.allowed_registries.
- `workflow_owners` (`lint.rules.workflow_owners.enabled`): nenhum proprietário do código revê as alterações dos workflows. Dê um proprietário a .github/ em CODEOWNERS e exija a sua revisão.
- `bot_automerge` (`lint.rules.bot_automerge.enabled`): um workflow funde os PR de um bot sem esperar pelas verificações nem limitar a atualização. Use a fusão automática com verificações obrigatórias, nunca --admin, e limite-a por tipo de atualização.
- `moving_tag` (`lint.rules.moving_tag.enabled`): uma ação é indicada por uma etiqueta ou ramo que se move por conceção. Fixe-a num commit ou, pelo menos, numa versão publicada.
- `tag_pin` (`lint.rules.tag_pin.enabled`): tudo por digest: uma ação não está fixada num commit. Fixe-a num commit; indique em lint.tag_required as ações que exigem etiqueta.
- `package_registry` (`lint.rules.package_registry.enabled`): um gestor de pacotes do repositório tem uma definição de registo insegura. Use https, obtenha os tokens do ambiente e um só índice.
- `package_lifecycle` (`lint.rules.package_lifecycle.enabled`): um ficheiro do repositório executa código ao instalar os pacotes. Verifique o que executa e instale sem scripts sempre que puder.
- `package_cooldown` (`lint.rules.package_cooldown.enabled`): o gestor de pacotes adota uma versão assim que é publicada. Defina uma idade mínima de publicação na sua configuração.
- `lockfile_integrity` (`lint.rules.lockfile_integrity.enabled`): falta um ficheiro de bloqueio ou um pacote dele não tem soma de verificação. Mantenha um lockfile com uma soma para cada pacote, obtido por https.
- `versioned_binary` (`lint.rules.versioned_binary.enabled`): há um binário compilado guardado no repositório. Compile-o na CI ou indique-o em lint.allowed_binaries com o seu sha256.
- `sts_policy` (`lint.rules.sts_policy.enabled`): uma política octo-sts é demasiado ampla, concede escrita ou falta para um workflow que a pede. Indique um subject exato, conceda só o necessário e mantenha uma política por identidade usada.
- `self_repository` (`lint.rules.self_repository.enabled`): um workflow chama o próprio repositório pelo nome completo e referência. Use a forma local ./caminho para executar o mesmo commit.
- `dependabot_cooldown` (`lint.rules.dependabot_cooldown.enabled`): o Dependabot propõe versões assim que são publicadas. Acrescente um cooldown a cada ecossistema do dependabot.yml.
- `evil_merge` (`lint.rules.evil_merge.enabled`): um commit de fusão altera um ficheiro onde não havia conflito. Veja o que a fusão acrescentou e passe as alterações reais para um commit revisto.
- `compromised_action` (`lint.rules.compromised_action.enabled`): uma ação que se sabe ter sido comprometida. Fixe-a num commit verificado por si ou substitua-a, e rode os segredos que as execuções puderam ler.
- `advisory_action` (`lint.rules.advisory_action.enabled`): a versão de uma ação tem um aviso de segurança publicado. Passe à versão corrigida indicada no aviso e rode os segredos se ele o pedir.
- `composite_action` (`lint.rules.composite_action.enabled`): uma ação composta usa, mais abaixo, uma ação não fixada. Escolha uma ação que fixe o que usa ou peça-o ao autor.
- `fresh_action` (`lint.rules.fresh_action.enabled`): uma versão de uma ação publicada há poucos dias. Aguarde o período de espera antes de a adotar e fixe-a por commit.
- `missing_action` (`lint.rules.missing_action.enabled`): a referência não contém nenhuma ação, ou o repositório da ação mudou. Indique o proprietário e o repositório atuais e uma referência com action.yml.
- `lint.scripts.enabled`: com `hidden_unicode` ativa, são lidos também os scripts executados e os de `.github`.
- `no_actions_updates` (`lint.rules.no_actions_updates.enabled`): nada mantém atualizadas as actions do repositório. Adicione uma entrada github-actions em .github/dependabot.yml, ou use o Renovate.
- `unknown_key` (`lint.rules.unknown_key.enabled`): uma chave que o GitHub não conhece nesse sítio. Verifique a ortografia e a indentação da chave.
- `invalid_matrix` (`lint.rules.invalid_matrix.enabled`): uma matriz que o GitHub não consegue expandir. Dê a cada eixo uma lista não vazia e exclua apenas eixos que existam.
- `invalid_glob` (`lint.rules.invalid_glob.enabled`): um filtro de ramo ou caminho que assim não pode corresponder. Corrija o padrão; não combine um filtro com a forma -ignore nem use só negações.
- `action_metadata` (`lint.rules.action_metadata.enabled`): o action.yml da sua própria action está incompleto ou desatualizado. Dê-lhe name, description e um runs.using suportado; cada passo run de uma action composta precisa de shell.
- `context_unavailable` (`lint.rules.context_unavailable.enabled`): um contexto que o GitHub não disponibiliza nessa chave. Passe o valor para uma chave onde o contexto exista, ou transmita-o por env ou outputs.
- `unknown_function` (`lint.rules.unknown_function.enabled`): uma função que o GitHub não tem, ou não nessa chave. Verifique o nome; as funções de estado vão em if: e hashFiles nos passos.
- `lint.evaluate.enabled`: condições e valores de matriz escritos no ficheiro retiram avisos de injeção impossíveis.
- `unreachable_job` (`lint.rules.unreachable_job.enabled`): um job que nenhum evento do workflow consegue iniciar. Corrija o if: ou o job de que depende, ou remova-o.
- `attack_path` (`lint.rules.attack_path.enabled`): alguém de fora tem um caminho de um gatilho até segredos, um token com escrita ou o seu runner. Quebre um elo: proteja o job, não use o conteúdo dele ou não deixe nada para alcançar.
- `lint.simulate.enabled`: os avisos atrás de uma barreira que alguém de fora não passa são só informação.
- `--questions` mostra para cada job quem o pode iniciar, de quem recebe conteúdo e se corre, marcando provado, suposto ou desconhecido.
- `reusable_call` (`lint.rules.reusable_call.enabled`): a chamada a um workflow reutilizável não corresponde ao que ele declara. Passe apenas entradas e segredos declarados, passe os obrigatórios e chame um ficheiro com workflow_call.
- `undeclared_reference` (`lint.rules.undeclared_reference.enabled`): um workflow lê uma entrada ou um segredo que não declara. Declare-o em workflow_call ou workflow_dispatch, ou corrija o nome.
- `unknown_with` (`lint.rules.unknown_with.enabled`): with: passa uma entrada que a action não declara. Use uma entrada indicada no action.yml dessa action.
- `--uses` mostra um registo por cada `uses:` (forma, ref, como está fixado, nota de versão). Lê por linhas: um `uses:` feito com âncoras ou mapas em linha não é visto.
- `lint.local_actions.enabled`: as actions compostas usadas pelos workflows são lidas com as regras ativas.
- `lint.actions_table.enabled`: `config/lint_actions.json` = `{"version": 1, "oldest_major": {"owner/name": 3}}`.
- `actionlint` (`lint.rules.actionlint.enabled`): resultado do actionlint (instalado neste computador). Siga a explicação do código do actionlint.
- `zizmor` (`lint.rules.zizmor.enabled`): resultado do zizmor (instalado neste computador). Siga a explicação do código do zizmor.
- `shellcheck` (`lint.rules.shellcheck.enabled`): resultado do shellcheck (instalado neste computador). Siga a explicação do código do shellcheck.
- `--startup` ajuda numa execução que não arrancou (STARTUP_FAILURE): correm só as regras de validade, todas ativas.
- `lint.strict_config.enabled`: entradas de segurança mal escritas e padrões inválidos ou descontrolados são nomeados em vez de descartados.
- `image_index_digest` (`lint.rules.image_index_digest.enabled`): o digest da imagem é o de uma plataforma, não o do índice da sua etiqueta. Fixe o digest do índice (o da etiqueta) para que cada arquitetura encontre a sua imagem.
- `image_stale_digest` (`lint.rules.image_stale_digest.enabled`): a etiqueta da imagem aponta agora para outra imagem, ou o registo já não tem esse digest. Leia de novo o digest da etiqueta e atualize a fixação, ou escolha uma imagem que ainda exista.
- `executed_sha` (`lint.rules.executed_sha.enabled`): uma execução descarregou uma ação por etiqueta ou ramo: o registo diz que commit correu de facto. Fixe a ação ao commit indicado, com a versão como comentário, e verifique esse commit uma vez.
- `mutable_ref_moved` (`lint.rules.mutable_ref_moved.enabled`): uma etiqueta ou ramo foi resolvido para outro commit diferente do da última execução lida. Trate-o como um possível ataque: compare os dois commits, fixe o que reviu e renove os segredos que essas execuções puderam ler.
- `unresolved_action` (`lint.rules.unresolved_action.enabled`): uma execução não encontrou uma ação: o registo diz porquê (uma referência que não existe, um repositório que mudou ou desapareceu). Indique o proprietário e o repositório atuais (o registo ou o GitHub dizem para onde foi) e uma referência que exista; se desapareceu, substitua a ação.
- `oidc_exchange` (`lint.rules.oidc_exchange.enabled`): uma execução não conseguiu trocar o seu token OIDC com a nuvem: o registo diz que fornecedor e que tipo de falha. Verifique três coisas em conjunto: id-token: write no trabalho, a audiência e o sujeito da política de confiança (o registo mostra o que foi enviado).
- `oidc_identity` (`lint.rules.oidc_identity.enabled`): um trabalho obtém credenciais da nuvem por OIDC com um sujeito que é só um ramo ou uma pull request, não um ambiente. Dê ao trabalho um ambiente com revisores obrigatórios e faça a política de confiança aceitar só repo:PROPRIETARIO/REPO:environment:NOME.
- `oidc_untrusted_action` (`lint.rules.oidc_untrusted_action.enabled`): uma ação de terceiros corre num trabalho que pode pedir o token de identidade da nuvem sem estar fixada por commit ou sem um proprietário de confiança. Indique a ação pelo seu commit completo e anote o proprietário em lint.cloud_trust_owners depois de a rever; nada é bloqueado, o resto só é assinalado.
- `oidc_subject` (`lint.rules.oidc_subject.enabled`): um trabalho obtém credenciais da nuvem por OIDC num ficheiro que também corre num evento que pessoas externas podem iniciar, ou com a permissão do token dada a todo o ficheiro. Dê id-token: write só ao trabalho que precisa dele, ponha-o atrás de um ambiente e mantenha fora do ficheiro que obtém credenciais da nuvem os eventos que pessoas externas podem iniciar.
- `phone_home_action` (`lint.rules.phone_home_action.enabled`): uma ação envia dados da execução para um serviço do seu autor. Certifique-se de que esse destino é uma escolha sua: leia o que envia e indique as ações que aceita em lint.phone_home_allowed. As cópias de ações mantidas alinhadas com um original movendo as etiquetas vão em `lint.phone_home_mirrors`: uma referência a uma delas que não seja um commit é indicada com o tipo `mirror`.
- `workflow_lockfile` (`lint.rules.workflow_lockfile.enabled`): falta o ficheiro de bloqueio dos workflows, ou não coincide com o que os workflows usam. Crie .github/workflows.lock.json com lint-workflows --make-lock, reveja-o numa pull request e renove-o quando uma ação mudar.
  Classes (`kind`): `no_token_permission`, `trust_denied`, `provider_missing`, `audience_mismatch`, `permission_denied`, `token_expired`; o fornecedor (aws, azure, gcp, octo-sts) e o sujeito que a execução enviou vão no detalhe.


## Ações que enviam dados (tabela incluída de `phone_home_action`)

| Ação | Host | O que é enviado | Licença | Fonte |
|---|---|---|---|---|
| `step-security/harden-runner` | stepsecurity.io | o que a execução faz na rede e nos seus ficheiros, para a página Insights do serviço | Apache-2.0 | https://github.com/step-security/harden-runner |
| `codecov/codecov-action` | codecov.io | os relatórios de cobertura e os dados do commit | MIT | https://github.com/codecov/codecov-action |
| `coverallsapp/github-action` | coveralls.io | os dados de cobertura da suite de testes | MIT | https://github.com/coverallsapp/github-action |
| `getsentry/action-release` | sentry.io | a versão e, se pedido, os mapas de código-fonte | Apache-2.0 | https://github.com/getsentry/action-release |
| `ossf/scorecard-action` | securityscorecards.dev | os resultados da análise, só com `publish_results: true` | Apache-2.0 | https://github.com/ossf/scorecard-action |

A licença é a que o GitHub indica para o repositório da ação; a fonte é a sua página. A tabela lista casos conhecidos, não é uma análise: uma ação que não consta não é declarada limpa.


**Um repositório que não foi escrito por si.** `actionlint`, `zizmor` e `shellcheck` são procurados apenas nas pastas absolutas do PATH, nunca na pasta atual nem dentro do repositório (no Windows só `.exe`), não recebem nenhum token nem outra credencial, ignoram os ficheiros de configuração do repositório e só são ativados pelo nome (`--select`) ou nas definições, não com `--init`. O git corre com os programas da configuração local desativados. Uma ligação que sai da pasta não é entregue a nada. Uma expressão cujas repetições podem apanhar o mesmo texto (`\s*\s*x`, `.*a.*b`) é recusada. A regra `pr_target` também vê `"on":` entre aspas, `refs/pull/N/merge` e `git fetch`/`gh pr checkout` do pull request. Uma leitura que falha, e uma regra ativada que não pôde correr (modo isolado ou sem `--check-actions`), dão o veredicto `unknown` e o código de saída 2 (a regra informativa `archived_action` apenas diz o que não conseguiu ler). Uma referência que o GitHub não mostra a este token é `not_visible`; o ficheiro de bloqueio assinala ainda `sha_moved` (a etiqueta ou o ramo significa hoje outro commit) e `ref_gone`.

## Ficheiro de bloqueio dos workflows (`workflow_lockfile`)

O ficheiro é `.github/workflows.lock.json` (JSON, no máximo 512 KiB). `lint-workflows --make-lock CAMINHO` imprime um; guarde-o no repositório e reveja-o como código. O formato deste ficheiro é provisório e próprio até existir um oficial.

```json
{"format": 1, "locked_at": "YYYY-MM-DD", "actions": {"owner/action@v4": {"sha": "<40 hex>", "repo_id": 123456}}}
```

`format` é 1. `locked_at` é o dia em que foi feito ou renovado. Cada chave de `actions` é o texto de `uses:` como está escrito (em minúsculas; com o caminho de uma ação numa pasta e de um workflow reutilizável). `sha` é o commit que a referência indicava. `repo_id` (opcional) é o número do repositório: sobrevive a uma mudança de nome e muda quando outra pessoa apaga o repositório e o cria de novo.

A regra assinala: `missing` (há ações externas e não há ficheiro), `unreadable`, `unlocked` (um `uses:` que não está no ficheiro), `sha_moved`, `ref_gone`, `sha_mismatch` (uma referência que é um commit indica outro commit), `bad_entry`, `stale` (mais antigo que `lint.lock_max_age_days`), `unowned` (o CODEOWNERS não cobre o ficheiro) e, perguntando ao GitHub dentro de `lint.online.max_calls`, `repo_changed` ou `repo_gone` (o número do repositório não é o do ficheiro).

## Regra `container_input_name`: entradas com hífen numa ação de contentor

Opcional (`lint.rules.container_input_name.enabled`, desligada por predefinição, gravidade `warn`). Para um repositório que tem uma ação executada num contentor (`runs.using: docker` em `action.yml`) procura a armadilha das entradas com hífen: o GitHub passa `fail-on-findings` ao programa como `INPUT_FAIL-ON-FINDINGS`, com os hífenes, pelo que um script que lê `INPUT_FAIL_ON_FINDINGS` nunca vê o valor (e um modo que só avisa deixa de funcionar em silêncio). O achado nomeia o script, a linha e a entrada; a forma de shell `$INPUT_FAIL-ON-FINDINGS` também é nomeada porque a shell corta o nome no hífen. Leia o valor com `printenv` ou a partir do ambiente da sua linguagem.

## Segurança do linter

As expressões escritas por si são recusadas se passarem de 200 caracteres, repetirem um grupo já repetido, repetirem uma alternativa, usarem referências anteriores ou tiverem mais de cinco repetições. O monitor assinala uma entrada mal escrita de `lint.ignore`. Um ficheiro de workflow que seja uma ligação para fora da pasta analisada não é lido.

## Sensibilidade e confiança

`--sensitivity auditor` (predefinição) mostra tudo, `pedantic` omite a confiança baixa, `regular` omite também a informação. `--min-confidence medium` define um mínimo. No ficheiro de política: `sensitivity`, `min_confidence`.

## Ignorar e filtrar

`--ignore ci.yml:unpinned_uses:6` omite um local, `--exclude-path 'release*'` alguns ficheiros, `--exclude-message 'actions/'` resultados pelo texto. A linha de comentário `# monitor-lint: ignore-file no_timeout` silencia uma regra em todo o ficheiro.

## Linha de base

Adote o linter sem ruído: `--write-baseline lint_baseline.json` uma vez e depois `--baseline lint_baseline.json`. Um resultado é reconhecido mesmo depois de o ficheiro ser editado noutro ponto.

## Isenções seguras

No ficheiro de política, `"never_suppress": ["secrets_in_clear"]` mantém uma regra visível digam o que disserem comentários, isenções ou filtros, e `"exempt_topics"` enumera tópicos. Experimente primeiro: `--preview-ignore ':release*:*'`.

## Grupos de regras

Os grupos são `supply_chain`, `permissions`, `secrets`, `injection`, `triggers`, `reliability` e `maintenance`. Exemplo: `--group secrets --breakdown`.

Mais opções de `lint_workflows.py`: `--check-with` (verifica with: contra o action.yml das actions; lê por gh os de terceiros (no máximo 20 chamadas)); `--never-suppress RULE` (uma regra que nenhum filtro ou linha de base pode ocultar); `--exempt-topic TOPIC` (com --remote: ignorar os repositórios com este tópico); `--skip-group GROUP` (omitir este grupo de regras).

## Primeiros passos

`--list-rules` mostra todas as regras; `--select injection --select pr_target` executa só essas; `--repos-file repos.txt` lê vários repositórios; `--init lint_policy.json` escreve uma primeira política.

## Formatos de saída

`--format github` dentro de um workflow anota as linhas. `--template '{file}:{line} {rule}'` compõe a sua linha. `--policy-schema > lint_policy.schema.json` ajuda o editor.

## Resumo e pull requests

`--summary` explica a passagem. Na verificação de uma PR: `--changed-from origin/main`. Se o git não puder comparar, o código de saída é 2, nunca um resultado limpo.

## De onde vêm os ficheiros

`--root-aware` permite executar o linter a partir de uma subpasta. `--branches main --branches release` lê também esses ramos (git local, sem rede); um resultado lista os seus `branches`. Uma âncora `&nome` é avaliada na sua linha e os usos `*nome` aparecem em `alias_lines`.

## Quem pode iniciar um workflow e diferenças entre relatórios

Classes: `outsider`, `privileged`, `scheduled`, `manual`, `code`. `--trigger-class privileged` mostra só workflows iniciados por esses eventos. `--report hoje.json` e depois `--explain-diff ontem.json hoje.json` diz o que mudou e porquê.

## Regras próprias

Ligue `lint.policy.enabled` e `lint.rules.custom.enabled` e, em `config/lint_policy.json`: `"custom": [{"id": "no-latest", "pattern": "runs-on:\\s*ubuntu-latest", "severity": "warn", "message": "Fixe a imagem do runner."}]`. O padrão é uma expressão simples sobre uma linha; um arriscado é recusado com o motivo. Uma IA nunca interpreta as regras.

## Veredicto e modo consultivo

`--decision` imprime `clear` (nada chega ao aviso), `review` (avisos), `block` (resultado grave) ou `unknown` (algo não foi lido, por isso nada se afirma). `--advisory` imprime-o e termina sempre com 0: útil durante a adoção.

## Fuzzing do leitor de workflows

`py -3 tools/fuzz_lint.py --seed 1234 --rounds 300` repete sempre as mesmas entradas estranhas e para com a semente e a ronda da primeira falha. Um fuzzer guiado por cobertura usa `fuzz_one(data)`; os seus ficheiros estão em `.clusterfuzzlite/`.

Uma linha com milhares de espaços é lida em tempo linear: o fuzzing mostrou que a pesquisa de `uses:` demorava segundos.
