# FoxxDesk 1.5.5 · relatório de migração e validação

14 de dezembro de 2026, 14h16 UTC · MGN Systems

## Origem e mudanças

| Item | Revisão ou resultado |
| --- | --- |
| Checkout original | `upgrade/foxxdesk-1.5.4` em `0f56d8b4a`, com o trabalho open source local preservado |
| Preparação open source incorporada à nova branch | `d3019b6c6` |
| RustDesk 1.5.4 | `244a2dc3e66453747902824b618f5a73dfd17d80` |
| RustDesk 1.5.5 | `c8fcee54fa301850cbe22190e0c2dc38ba4f67bf` |
| ZIP fornecido | SHA-256 `3ce62846fe090cb50dc879cd5e89e4429a873a3b18a7d706df718d8c038aa04e`. CRC válido e todos os 1.134 arquivos conferidos byte a byte com o tag |
| hbb_common | Mesmo gitlink upstream nas duas versões, `4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae`. O fork da 1.5.5 usa `0287ec44cb5be2771f418e095d796f1e55db4ce8` com origem no mesmo gitlink |
| Branch de trabalho | [upgrade/foxxdesk-1.5.5](https://github.com/MGuimaraesN/FoxxDesk/tree/upgrade/foxxdesk-1.5.5), criada em worktree separado |
| Versões | Cargo e empacotador 1.5.5, Flutter 1.5.5+73. As versões de compiladores e dependências nativas estão na [matriz](COMPATIBILITY-1.5.5.md) |

A integração de três vias usou a árvore 1.5.4 upstream como base. A diferença oficial cobre 61 arquivos e inclui alterações de seleção de sessão no Flutter, clipboard em Windows e macOS, autenticação do IPC portátil no Windows e ciclo de vida do uinput em Linux. Foram integrados quatro arquivos novos. O conflito do macOS foi resolvido levando a remoção do antigo detector de proprietário junto com as outras mudanças upstream do clipboard. A suíte Rust detectou uma truncagem na resolução do conflito em coreano. A tabela foi restaurada e as suítes foram executadas novamente. O inventário completo de arquivos do upgrade está em `git diff --name-status d3019b6c6..HEAD` na worktree.

O SHA da licença de repositório permaneceu igual. As dependências próprias preservadas incluem o lockfile com `crossbeam-channel` 0.5.15. O OSV sinalizou 55 pacotes e 87 grupos no lockfile de Rust da branch, com o alerta de `crossbeam-channel` ausente. GitHub mantém CodeQL semanal, alerta de dependências e reporte privado. O CodeQL ativo na `main` analisa Actions, Rust, Python e C/C++. Os alertas da branch padrão e a chave Firebase histórica descrita na [auditoria anterior](AUDITORIA.md) permanecem em triagem. O scanner de artefatos identifica marcadores de chaves privadas sem reproduzir valores.

## Causas e correções de build

| Alvo | Evidência e ação |
| --- | --- |
| Android ARMv7 e x86-64 | Maven Central devolveu HTTP 429 para JavaWriter 2.5.0 e ASM 9.1. O fallback anterior injetava um repositório de projeto num build incluído que exige repositórios de settings. O wrapper verifica o manifesto local e o Gradle usa `settings.dependencyResolutionManagement`. O segundo ciclo produziu e validou o APK ARMv7 com versionCode 1073 e ELF ARM32 e o APK ARM64 com versionCode 2073 e ELF ARM64. O certificado de depuração difere do usado no candidato ARM64 e a release exige uma chave de distribuição comum. Um fixture Gradle 8.11.1 offline resolveu ambos os JARs com `FAIL_ON_PROJECT_REPOS`. [Falha ARMv7](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49293310607/job/151670866121) |
| Sciter Linux ARMv7 | Dois jobs de 1.5.4 foram interrompidos aos 21.615 e 21.616 segundos. O bootstrap de CMake levou cerca de 58 min, a segunda compilação serial levou cerca de 2h44 e a montagem do vcpkg concluiu perto de 4h11, antes das dependências e do cliente. Aos 52 minutos a nova execução ainda estava no passo do builder, sem uma medida final pós-mudança. Foram preservados CMake, NASM, Rust, Sciter e o baseline ARMv7. O bootstrap de CMake usa quatro processos e a compilação desativa testes de ferramentas que não serão executados. O runner histórico registrou 15.988 MiB de RAM e 12.287 MiB de swap provisionada. Os logs disponíveis não registraram o pico de uso. A imagem ARM usa o digest verificado no log histórico e uma saída BuildKit detalhada. [Log histórico](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/48292091288/job/148262023135) |
| Windows x64 e ARM64 | O instalador legado do Flutter dependia de `unzip` ausente e retornava sucesso sem extrair o SDK. A instalação agora confere SHA-256 e usa `tar.exe`. A etapa ARM64 confirma Dart e engine nativos. A cópia obrigatória de `Runner.res` falha de forma explícita quando o arquivo falta. O EXE Sciter usa os recursos compilados pelo seu próprio Cargo. O ciclo seguinte gerou o MSI x64, instalou e desinstalou em runner nativo. O EXE x64 desse ciclo reprovou por falta de CompanyName. O Cargo do empacotador já declara MGN Systems nas revisões seguintes. [Falha Windows ARM64](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49293310607/job/151670866284) |
| Linux RISC-V | A instalação do ambiente cruzado encontrou conflitos Multi-Arch nos runtimes GCC. A etapa usa as fontes oficiais do Ubuntu e solicita as duas arquiteturas dos runtimes na mesma transação. [Falha RISC-V](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49293310607/job/151670866051) |
| AppImage/Flatpak | A inspeção dos AppImages x86-64 e ARM64 encontrou o rótulo visível em minúsculas, gerado pela receita. As receitas agora definem FoxxDesk e o workflow mantém o nome publicado do arquivo. O build Flatpak instala o AppStream explicitamente. |
| macOS | O Apple Silicon chegou à inicialização, mas o bundle falhou no `codesign --verify --deep --strict`. O empacotador copiava o serviço auxiliar depois da assinatura inicial do Flutter. O build agora sela novamente o bundle após a cópia, antes de gerar DMG. A assinatura Developer ID e a notarização dependem das credenciais de distribuição. O job Intel passou de 56 minutos na instalação do Homebrew. A etapa ganhou limite explícito e usa as fórmulas presentes no runner. [Smoke test Apple Silicon](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49302062998) |
| Linux Sciter | O smoke test expôs um caminho de biblioteca inválido fora do prefixo de instalação e um ícone RustDesk embutido na janela remota. O carregamento mantém o caminho instalado e permite a descoberta normal quando esse arquivo não existe. O ícone incorporado vem dos ativos FoxxDesk usados na distribuição. |

Os caches de builders seguem a arquitetura, o recipe resolvido, as dependências e os digests. Gradle só restaura seu cache em desenvolvimento com Smart Cache ativo. O modo de release usa `smart_cache=false`, e os binários são sempre construídos pelo job do alvo. O workflow de release envia pacotes para inspeção antes de anexá-los ao rascunho. As verificações incluem versão, arquitetura, metadados, strings e integridade. As [regras de classificação](ARTIFACT-AUDIT.md) registram os identificadores técnicos e atribuições preservados.

## Rebrand e superfície de regressão

O modo 1.5.5 do script principal usa [foxxdesk.toml](../foxxdesk.toml) e calcula o delta de uma revisão FoxxDesk commitada em relação ao commit upstream autenticado pela tag. Apliquei a transformação a uma extração limpa do ZIP, incluindo o submódulo fixado, e confirmei zero mudanças na segunda execução. As ferramentas históricas da 1.5.4 estão na sua branch de manutenção. O [guia 1.5.5](REBRANDING.md) documenta a aplicação dos dois componentes. A estratégia evita repetir as substituições globais, downloads implícitos, sobrescritas e vários overrides do script histórico na versão nova. Os testes verificam os metadados e a string `powered_by_me` de todas as tabelas de tradução. Fixes de apresentação limitam-se a textos, ícones e metadados, incluindo o bundle Apple e os atalhos e pacotes Linux.

| Caminho existente alterado | Comportamento e necessidade |
| --- | --- |
| `src/{flutter.rs,flutter_ffi.rs,ipc.rs,platform/linux.rs,server/portable_service.rs,server/uinput.rs,server/connection.rs}`, `libs/{base,clipboard,enigo,scrap}` | Delta upstream de sessão, entrada, autenticação portátil, clipboard e JNI, necessário para migrar a base. Os novos módulos ficam junto aos módulos upstream correspondentes. |
| `flutter/lib`, `src/lang`, `src/ui.rs`, `src/ui/index.tis` | Ajustes upstream e identidade visível. O status institucional, a URL, o ícone da janela Sciter e a apresentação da sessão vêm desses pontos de exibição. |
| `Cargo.toml`, `Cargo.lock`, `libs/portable/Cargo.toml`, `flutter/pubspec.yaml`, `flutter/android`, `flutter/ios`, `flutter/macos` | Fontes de versão ou identidade que alimentam os executáveis e pacotes nativos. |
| `build.py`, `res/PKGBUILD`, `res/rpm*.spec`, `appimage/AppImageBuilder-*.yml`, `flatpak` | Versões e site nos formatos Linux. Esses arquivos alimentam a identidade e atualização do pacote no sistema. |
| `.github/workflows/{foxxdesk-build,flutter-build,quality,playground}.yml`, `scripts/foxxdesk_ci_builder.py` e scripts Gradle | Execução dos alvos, cache, repositório Maven, inspeção e coleta. As mudanças mantêm todos os alvos existentes. |
| `scripts/{apply_foxxdesk_rebrand,foxxdesk_identity,install_foxxdesk}.py` | Entrada do rebrand 1.5.5, com validação das duas fontes a partir de revisões fixadas. |
| READMEs, arquivos de governança, guias e `site/` | Preservam a preparação open source e documentam a nova versão, evidências, suporte e website. |

## Testes e evidências locais

| Validação | 1.5.4 | 1.5.5 |
| --- | ---: | ---: |
| Cargo workspace Linux | 444 | 449, 2 ignorados |
| Rust DRM e wake | 277 | 282, 1 ignorado |
| Scrap com DRM | 20 | 20 |
| Clipboard Unix | 21 | 21 |
| Flutter SDK 3.24.5 | 198 | 203, 1 ignorado |
| Tooling Python | 37 | 40 |
| Metadados de atualização | 12 | 12, 2 exclusivos de macOS ignorados |

Passaram Actionlint, verificação do preflight JNI para 17 classes e `ffi.FFI`, verificação dos seis arquivos Maven, links internos dos guias e validação AppStream. O metainfo Flatpak ainda aponta falta de histórico de releases como observação de catálogo.

O DEB Sciter Linux x86-64 construído localmente passou em inspeção, atualização real de 1.5.4 para 1.5.5, inicialização e desinstalação em Ubuntu 24.04 descartável. Dois clientes foram conectados numa rede Docker interna, com renderização da tela do dispositivo controlado e clique remoto que encerrou sua janela de teste. Em outro ensaio isolado, dois clientes usaram `hbbs` e `hbbr` do RustDesk Server OSS 1.1.16 com chave pública configurada. O controlador exibiu a tela, forçou relay e clicou na janela remota. A [captura do relay](screenshots/foxxdesk-1.5.5-self-hosted-relay.png) mostra um ID descartável de laboratório. Áudio, clipboard e transferência de arquivos continuam como itens próprios da validação funcional. As capturas [Sciter](screenshots/foxxdesk-1.5.5-linux-sciter.png), [sessão remota](screenshots/foxxdesk-1.5.5-sciter-session.png) e [Flutter](screenshots/foxxdesk-1.5.5-linux-settings.png) vieram de builds 1.5.5. O DEB Flutter x86-64 da CI também foi instalado, aberto e desinstalado. Os demais resultados ficam na [tabela individual de candidatos](ARTEFATOS-1.5.5.md).

A execução completa gerou um SBOM CycloneDX 1.6 com 1.563 componentes. O ZIP da CI foi confrontado com o digest da API. Para a revisão `40ef12c7`, o SBOM `foxxdesk.sbom.json` tem SHA-256 `5e0b0b7b313789cc247e9d353b21f74b5e775640e375008bafeccb665cde181f` e o arquivo de fonte com o submódulo tem SHA-256 `9bf18c5da762673a24cc72b2d3ef34e1af0949c6140d0a2457494f7043d2039f`. Esses arquivos identificam o candidato da execução, os assets finais serão gerados a partir da tag aprovada.

## Tempos medidos dos jobs

- Linux RISC-V passou do erro de preparação em 2min45s para um DEB verificado em 22min04s.
- Linux Sciter x86-64 passou em 26min50s. Os builds Flutter x86-64 e ARM64 duraram 25min43s e 32min52s.
- Android ARM64 gerou um APK em 24min20s. A reexecução ARMv7 passou em 22min48s com o Maven local verificado. Os jobs originais ARMv7 e x86-64 falharam no Gradle após 21min01s e 20min41s.
- O macOS Apple Silicon gerou o DMG em 36min54s e o smoke nativo executou em 30 segundos. O iOS compilou em 30min47s e disponibilizou a biblioteca estática.
- Os dois jobs AppImage do primeiro candidato levaram 81 e 95 segundos depois que os DEBs de entrada ficaram disponíveis.

## GitHub, website e distribuição

- [Validação inicial completa](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49293310607), [reexecução Windows e RISC-V](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49295659234) [reexecução Android](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49298987981) [build completo com auditoria pós-build](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49300448330) e [nova matriz limpa após as correções](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49303538157).
- [Repository quality](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49301923636), [smoke macOS ARM64](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49302062998), [ciclo AppImage cancelado](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49302190264) e [reempacotamento macOS](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49302830834).
- GitHub está com descrição, domínio oficial, Discussions e reporte privado. O [Community Profile](https://github.com/MGuimaraesN/FoxxDesk/community) continua em 85%. Reconhecer os templates da branch de atualização exige integrá-los à branch padrão.
- A [landing page bilíngue](WEBSITE.md) foi gerada e o [preview da CI](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49297573378) passou. O domínio retornou NXDOMAIN. DNS e HTTPS públicos estão pendentes da configuração da hospedagem.
- O [rascunho FoxxDesk 1.5.5](https://github.com/MGuimaraesN/FoxxDesk/releases/tag/untagged-f36310cf6a105e9260e7) existe como rascunho privado de release, ID `481687202`. A tag definitiva e os instaladores desse rascunho aguardam o mesmo commit aprovado em toda a matriz. Não há publicação definitiva e a `main` permanece intacta.
- Os [materiais de lançamento](marketing/LAUNCH.md) cobrem os canais pedidos. As [métricas reproduzíveis](COMMUNITY.md#repeatable-snapshots) usam a API oficial. A primeira coleta registrou zero estrelas e forks, 136 eventos de download de instaladores históricos, zero PRs externos e três issues reais. A primeira coleta ainda não tem uma série para calcular crescimento.
- Para Codex for Open Source, há evidência da manutenção, da auditoria e do cuidado com os builds. Uma candidatura fica mais bem fundamentada com uma release verificável, validação self-hosted independente e histórico de contribuições externas. [Critérios da OpenAI](https://openai.com/form/codex-for-oss/).
