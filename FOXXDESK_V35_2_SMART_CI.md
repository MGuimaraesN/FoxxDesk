# FoxxDesk V35.2 — Smart CI com hotfix de build (extensão da V35.1)

## V35.2.2 — recuperação Android e cache

O erro `Unresolved reference RdClipboardManager` ocorreu no job Android ARM64, commit `b0f47efe`. O rebranding anterior convertia a regra `rustdesk` do `.gitignore` em `foxxdesk`, que também ignorava a pasta Kotlin `com/foxxdesk`. A regra agora é `/foxxdesk`; o instalador restaura apenas fontes Kotlin ausentes da base 1.5.4, corrige o import legado de `ffi.kt` quando necessário e adiciona um preflight nos dois jobs Android. A biblioteca JNI mantém seu nome original por compatibilidade. Corrigida também a caixa da família de fonte `GestureIcons`.

O cache de instalação interno do `lukka/run-vcpkg` volta à condição upstream nos builds Android com artefatos; o cache binário moderno permanece. No log, esse cache binário foi salvo às 23:49:09 UTC. Outros avisos de cache, fontes e dependências ainda podem aparecer. Não atualizamos indiscriminadamente as versões de dependências.

Atualização em checkout já rebrandizado:

```bash
unzip -o ~/Downloads/FoxxDesk-V35.2.2-Unificado.zip -d . -x res/icon.png
python3 scripts/install_foxxdesk.py --target . --ci-only --apply --yes
git add -A -- .gitignore flutter/android/app/src/main/kotlin flutter/lib/mobile/widgets/gesture_help.dart .github/workflows scripts README_FOXXDESK_V35_2.md FOXXDESK_V35_2_SMART_CI.md
python3 scripts/foxxdesk_android_check.py --target . --require-tracked
git diff --cached --check
```

Se houver outros arquivos modificados pelo instalador (por exemplo MSI ou Opus em atualização de V35.1), revise e inclua explicitamente antes do commit. O instalador não altera o índice do Git nem publica commits.

Validação: 20 testes anteriores + 6 testes Android, incluindo reprodução real com `git check-ignore`, recuperação, arquivos não versionados e idempotência. Aplicação sobre fixture derivada da fonte original 1.5.4 com pasta Kotlin ausente; YAML com 18 jobs e dois preflights. Compilação real Android ainda pendente.

## Correção V35.2.1 — HTTP 422

A geração de condições de cache não emite mais barras invertidas antes das aspas em `github.ref`. O instalador também repara as cinco condições inválidas em workflows já marcados como Smart CI V35.2. Para atualizar uma instalação existente, extraia o ZIP sem sobrescrever `res/icon.png` e execute `python3 scripts/install_foxxdesk.py --target . --ci-only --apply --yes`. A validação local inclui uma checagem específica de aspas nas expressões, quatro regressões novas e comparação entre workflow recém-gerado e reparado. Não equivale à validação completa do parser GitHub Actions nem a um build real.

## Instalação na branch já rebrandizada

Este pacote **não** substitui a personalização V35.1, `res/icon.png`, a configuração do servidor ou o submódulo `hbb_common`. Extraia na raiz do FoxxDesk. Ele contém scripts de CI, correções direcionadas ao código do instalador MSI e ao overlay Opus, testes e esta documentação. Não é necessário executar o rebrand novamente.

```sh
cd /home/mateus/_Projects/FoxxDesk
git switch upgrade/foxxdesk-1.5.4
python3 scripts/test_foxxdesk_smart_ci.py
python3 scripts/enable_foxxdesk_smart_ci.py --target . --dry-run
python3 scripts/enable_foxxdesk_smart_ci.py --target . --apply
git diff -- .github/workflows/foxxdesk-build.yml .github/workflows/flutter-build.yml
```

O instalador faz backup dos arquivos alterados e informa o caminho. Ele não executa `git add`, commit ou push. Reaplicação é idempotente. Caso a estrutura upstream não corresponda aos pontos conhecidos, interrompe antes de escrever os workflows. Não remova o marcador `# FoxxDesk Smart CI V35.2` de um workflow já transformado. Este hotfix pode ser aplicado sobre a V35.1 ou sobre a V35.2 original. O instalador preserva o marcador e aplica as correções idempotentes à estrutura existente.

```sh
git add .github/workflows/foxxdesk-build.yml .github/workflows/flutter-build.yml \
  scripts/enable_foxxdesk_smart_ci.py scripts/foxxdesk_ci_builder.py \
  scripts/test_foxxdesk_smart_ci.py scripts/foxxdesk_ci_hotfix.py \
  .github/workflows/bridge.yml .github/workflows/third-party-RustDeskTempTopMostWindow.yml \
  res/msi/CustomActions/CustomActions.cpp res/vcpkg/opus/portfile.cmake \
  FOXXDESK_V35_2_SMART_CI.md
git diff --cached --check
git commit -m "fix(ci): update FoxxDesk V35.2 build and packaging"
git push origin upgrade/foxxdesk-1.5.4
```

Se o `gh` pedir o remoto padrão, execute `gh repo set-default MGuimaraesN/FoxxDesk`. Primeiro teste o grupo que falhou anteriormente:

```sh
gh workflow run foxxdesk-build.yml --ref upgrade/foxxdesk-1.5.4 \
  -f build_mode=custom -f targets=linux-sciter -f smart_cache=true \
  -f publish_release=false -f upload_artifact=true
gh run list --branch upgrade/foxxdesk-1.5.4 --limit 5
```

Depois de aprovar o primeiro build, execute novamente os mesmos comandos. Os logs e o Job Summary deverão mostrar `cache=HIT` no mesmo mês e com as mesmas entradas. `MISS` significa criação local (e publicação se o modo inteligente estiver ativado). O modo clean não publica imagens GHCR.

## Modos do workflow `FoxxDesk Build`

- `fast`: grupos Windows, Linux Flutter e Android; inclui as matrizes existentes desses grupos. Não é um build único x64.
- `custom`: `targets` é uma lista de grupos separada por vírgulas, sem espaços: `windows,linux,linux-sciter,android,macos,ios,riscv64,appimage,flatpak`. AppImage e Flatpak puxam seus pré-requisitos automaticamente. A seleção é por grupo, não por arquitetura individual.
- `full`: todos os jobs habilitados na base (o Web permanece desativado como no upstream).
- `smart_cache=true`: teste manual com cache; não publica releases. `upload_artifact=true` é obrigatório para o workflow manual, pois o upstream condiciona vários jobs à geração dos artefatos. Os artefatos ficam na execução do Actions.
- `publish_release=true`: exige `build_mode=full` e `smart_cache=false`. Preserva o fluxo de release sem cache compartilhado. Não habilita a publicação de metadados de atualização assinados do RustDesk upstream. É uma opção de lançamento **somente após homologação real**.

## Builders e invalidação

Gerenciados no GHCR:

- `ghcr.io/<owner>/<repo>-builder-flutter-x86_64`
- `ghcr.io/<owner>/<repo>-builder-flutter-aarch64`
- `ghcr.io/<owner>/<repo>-builder-sciter-x86_64`
- `ghcr.io/<owner>/<repo>-builder-sciter-armv7`

Cada imagem recebe uma tag `sha-<SHA-256>` do contexto real: digest da imagem base resolvido no registry, arquitetura, receita de instalação renderizada, SDKs e patches, versão do gerenciador e janela mensal. Para Sciter, inclui também manifesto efetivo do Vcpkg, configuração de registro builtin, overlays, triplets e comandos de instalação de bibliotecas. Novas dependências, remoções, versões e alterações dos arquivos incluídos invalidam a chave. A aplicação Rust/Flutter não é copiada para a imagem. Para Flutter Linux, bibliotecas Vcpkg são preparadas no host e aproveitam o cache binário por ABI existente; a imagem contém o ambiente e SDK Rust/Flutter. O primeiro build é naturalmente mais lento; a economia de tempo depende do custo de download e do volume da imagem.

O ARMv7 usa Ubuntu x86_64 com QEMU, verificação de execução ARMv7 e `--platform linux/arm/v7` explícito. Mantém `make -j1`, Cargo `--jobs 1` e os controles de LTO do ARMv7 para evitar OOM. Sciter x64 usa até 3 jobs Cargo. Linux Flutter ARM64 continua no runner nativo. As outras plataformas mantêm seus fluxos originais; caches Vcpkg e SDK Flutter disponíveis são habilitados para testes manuais sem release. RISC-V, Flatpak, AppImage e Apple/Windows/Android não ganham imagens GHCR próprias nesta etapa.

Quando a imagem existe, o gerenciador valida o rótulo, executa smoke test offline, resolve o digest e usa esse digest no build. Se o manifesto estiver realmente ausente, constrói e valida antes de enviar. Se a imagem existente falhar no smoke test, usa uma tag de reparo separada; a original não é sobrescrita. Se o reparo também falhar, interrompe. Erros de autenticação ou rede não são tratados como imagem inexistente. Uma chave nova é gerada no primeiro build de cada mês (não há job agendado que publique sem demanda). Para reconstrução manual, altere a variável de repositório `FOXXDESK_BUILDER_EPOCH`, por exemplo:

```sh
gh variable set FOXXDESK_BUILDER_EPOCH --body "2"
```

O GHCR requer permissão `packages: write` para o workflow. O pacote é associado ao repositório pelo rótulo OCI. Se houver erro de autenticação, confira a vinculação do pacote e as permissões do Actions no GitHub. Não use tokens pessoais com permissões amplas por padrão. A publicação automática é restrita a workflow manual e a imagens de teste, com serialização por arquitetura (o GitHub pode substituir jobs pendentes de uma mesma fila). Não execute branches de terceiros não revisadas com essas permissões. As tags são tratadas como imutáveis pelo gerenciador, mas permissões do registry ainda precisam ser administradas. Imagens antigas são mantidas para rollback; não há exclusão automática, pois não foi implementado um inventário confiável de referências. A atualização mensal não garante correções de segurança de distribuições EOL (Ubuntu 18.04). Não há scanner CVE obrigatório nesta entrega.

## Futuras versões

O gerenciador de imagens é independente do número da versão do FoxxDesk. Depois do rebrand compatível com a nova tag, reaplique esta extensão sobre o workflow novo. Se a estrutura continuar compatível, o instalador extrai os novos blocos e as chaves mudam somente onde necessário. Se a estrutura, base, arquitetura ou registro nativo mudar para um formato não suportado, ele falha explicitamente para revisão. A V35.1 de rebrand continua restrita à 1.5.4; esta extensão não transforma a V35.1 em um rebrand universal.

## Validação e limitações

- 20 testes unitários offline passaram (incluindo cinco regressões do hotfix e quatro do HTTP 422): adição/remoção de dependências, patches e overlays, estabilidade do hash após mudanças de aplicação, arquitetura/base/epoch/receitas, rejeição de symlinks e expressões não resolvidas, erro de registry, layout desconhecido, idempotência e proteção de release.
- Aplicação em cópia do RustDesk 1.5.4 após aplicar a V35.1 offline e atualização de uma V35.2 original: ambas produziram o mesmo workflow; reaplicação sem mudanças; YAML carregado e 18 jobs preservados. Gates de publicação e arquitetura ARMv7 inspecionados.
- O ZIP oficial não possui o conteúdo do submódulo; a execução de rebrand offline reportou essa ausência (esperada). A extensão não altera esse submódulo.
- Não houve Docker, GHCR, compilação Cargo/Flutter, actionlint, homologação de executáveis nem benchmark real neste ambiente. O primeiro teste no Actions ainda é necessário. Nenhum push ou alteração remota foi efetuado pelo assistente.


## Hotfix — diagnóstico dos logs de 08/12/2026

A execução do commit 46757083a para Windows x64 terminou com publicação do MSI e EXE, e os dois builds MSI registraram 40 avisos e zero erros cada. O job Linux Sciter ARMv7 anterior falhou com `exec /bin/sh: exec format error` e `InvalidBaseImagePlatform`. Não foram disponibilizados logs de todos os outros jobs, portanto não se presume que todos os demais builds tenham passado.

Correções aplicadas:

- SBOM: mantém Syft e SHA-256 originais; gera `foxxdesk.sbom.json` no modo full e guarda como artifact `foxxdesk-sbom`, com retenção de 30 dias. Não publica na release. Em repositório público, artifacts de Actions não são confidenciais: o objetivo é separar a distribuição do inventário, não esconder dependências.
- Artefatos `rustdesk-unsigned-*`: nomes normalizados tanto no upload quanto no download para Windows, macOS, MSI e packer. Mantém o arquivo `foxxdesk-<versão>-unsigned.tar.gz` no fluxo completo de release, pois faz parte do fluxo upstream de clientes personalizados.
- C++ MSI: compara retorno de ShellExecuteW como INT_PTR, usa formato de log de 64 bits, passa endereço do DWORD para RegSetValueExW e usa size_t para índices de cópia. Preserva as demais funções, serviços e GUIDs.
- Opus 1.5.2: segue a opção `OPUS_STATIC_RUNTIME` para o CRT solicitado pelo triplet Vcpkg, sem ignorar a validação de linkagem. O portfile alterado invalida a ABI do cache Vcpkg e a chave de imagens Sciter afetadas.
- Node.js: checkout, github-script, setup-msbuild e gh-release atualizados para versões Node 24 com SHAs fixos, nos workflows de build e auxiliares utilizados. O antigo flutter-action 2.12.0 continua com cache desabilitado porque chama cache@v3 internamente; não substitui a versão do Flutter exigida pelo projeto. Ainda podem surgir avisos de Node 20 nas actions LLVM antigas e em outras dependências transitivas.
- ARMv7: preserva a correção Smart CI, runner x64 com QEMU, plataforma Docker explícita, LTO thin e limites de compilação. Windows x86 preserva os parâmetros --force-non-host já presentes na versão 1.5.4.

Não foram suprimidos os warnings WiX ICE60, ICE61 e ICE84: os arquivos de terceiros colhidos no MSI não devem receber idiomas fictícios; alterar a política de reinstalação da mesma versão ou a sequência InstallValidate sem testar upgrade, reparo e desinstalação pode quebrar o instalador. Os warnings C++ e CRT tratados também precisam ser confirmados por compilação real. As quatro atualizações de actions têm referências fixadas nas releases oficiais:

- https://github.com/actions/checkout/releases/tag/v5.0.0
- https://github.com/actions/github-script/releases/tag/v8.0.0
- https://github.com/microsoft/setup-msbuild/releases/tag/v3.0.0
- https://github.com/softprops/action-gh-release/releases/tag/v3.0.3
- https://learn.microsoft.com/en-us/windows/win32/api/shellapi/nf-shellapi-shellexecutew
- https://learn.microsoft.com/en-us/windows/win32/api/winreg/nf-winreg-regsetvalueexw
- https://sources.debian.org/src/opus/1.5.2-2/CMakeLists.txt

Para testar Windows sem publicar release:

```sh
gh workflow run foxxdesk-build.yml --ref upgrade/foxxdesk-1.5.4 \
  -f build_mode=custom -f targets=windows -f smart_cache=true \
  -f publish_release=false -f upload_artifact=true
```

O SBOM existente na release anterior não será removido retroativamente pelo instalador. Se quiser excluir apenas esse asset já publicado, execute:

```sh
gh release delete-asset foxxdesk-1.5.4 rustdesk.sbom.json --yes -R MGuimaraesN/FoxxDesk
```

Nenhuma exclusão remota é realizada automaticamente. Este pacote é um hotfix de infraestrutura, não uma nova versão do aplicativo. Não foram executados compiladores Windows, containers, GitHub Actions nem publicação no GHCR neste ambiente. Valide os jobs no GitHub antes de publicar a release final.
