# FoxxDesk V35.2 — pacote unificado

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

Rebranding V35.1 + Smart CI V35.2 Hotfix, em um único ZIP e com um instalador de entrada. Os scripts originais são preservados; o instalador coordena as etapas e verifica os códigos de retorno. Compatível com a base 1.5.4, não com uma futura tag ainda não homologada.

## Instalação do zero (Linux)

Pré-requisitos: Git, GitHub CLI, unzip, Python 3.11+ e Pillow. Exemplo para Debian/Ubuntu:

```bash
sudo apt install -y git gh unzip python3 python3-venv
python3 -m venv ~/.venvs/foxxdesk
source ~/.venvs/foxxdesk/bin/activate
python -m pip install Pillow
cd /home/mateus/_Projects
git clone --branch 1.5.4 --recurse-submodules https://github.com/rustdesk/rustdesk.git FoxxDesk-clean
cd FoxxDesk-clean
git switch -c rebuild/foxxdesk-1.5.4-v35.2
git remote rename origin upstream
git remote add origin https://github.com/MGuimaraesN/FoxxDesk.git
unzip -o ~/Downloads/FoxxDesk-V35.2.2-Unificado.zip -d .
python3 scripts/install_foxxdesk.py --target . --dry-run
python3 scripts/install_foxxdesk.py --target . --apply --yes
```

O comando executa os 20 testes do Smart CI, o rebranding (incluindo ícones) e o Smart CI Hotfix. O modo dry-run aplica ambas as fases em cópia temporária; não altera as fontes do checkout. O instalador usa a configuração e imagem padrão da V35.1; opções `--server`, `--relay`, `--key`, `--homepage`, `--maintainer-email`, `--icon-source` podem ser informadas. Não coloque chaves privadas nessas opções. O ZIP contém a imagem padrão personalizada `res/icon.png`.

Códigos de saída: 0 = aplicação local sem a pendência detectada; 1 = falha (não publicar; ver relatórios e backups); 2 = rebranding e CI aplicados, mas falta publicar o submódulo. Um dry-run não verifica os gitlinks remotos. Uma falha na segunda fase não desfaz a primeira; os backups dos scripts originais permanecem disponíveis.

## Publicar o submódulo (somente instalação do zero)

Antes de executar comandos Git nele, verifique se o resultado aponta para a pasta `libs/hbb_common`, e não a raiz do FoxxDesk:

```bash
git -C libs/hbb_common rev-parse --show-toplevel
git -C libs/hbb_common status --short
```

Se o submódulo estiver correto e modificado pelo rebranding, use uma branch nova (se já existir, escolha outro nome; não force push):

```bash
git -C libs/hbb_common switch -c rebuild/foxxdesk-1.5.4-v35.2
git -C libs/hbb_common remote add foxxdesk https://github.com/MGuimaraesN/hbb_common.git
git -C libs/hbb_common add src/config.rs
git -C libs/hbb_common diff --cached
git -C libs/hbb_common commit -m "feat: FoxxDesk 1.5.4 branding"
git -C libs/hbb_common push -u foxxdesk rebuild/foxxdesk-1.5.4-v35.2
```

Só depois de confirmar o push, configure a URL e a branch no pai:

```bash
git submodule set-url libs/hbb_common https://github.com/MGuimaraesN/hbb_common.git
git submodule set-branch --branch rebuild/foxxdesk-1.5.4-v35.2 libs/hbb_common
git submodule sync --recursive
git add .gitmodules libs/hbb_common
git submodule status --recursive
```

## Atualizar uma V35.1 ou V35.2 existente

Não reaplique o rebrand sobre um workflow Smart CI. Preserve seu ícone, servidor e identidade. Em uma branch própria, com alterações anteriores registradas:

```bash
unzip -o ~/Downloads/FoxxDesk-V35.2.2-Unificado.zip -d . -x res/icon.png
python3 scripts/install_foxxdesk.py --target . --ci-only --dry-run
python3 scripts/install_foxxdesk.py --target . --ci-only --apply --yes
```

O modo `--ci-only` não reexecuta o rebranding e não altera o submódulo; o Hotfix continua alterando os arquivos de build/MSI previstos. O ZIP também contém os scripts de rebrand V35.1; revise o diff se tiver customizações locais nesses scripts.

## Commit e build

Antes de adicionar arquivos, exclua relatórios e backups locais (ajuste conforme os relatórios gerados):

```bash
cat >> .git/info/exclude <<'EOF'
.rebrand_backup/
.icon_asset_backup/
__pycache__/
rebrand_report.md
rebrand_v35.log
icon_assets_report.md
EOF
git status --short
git add -A
git diff --cached --check -- . ':(exclude)*.patch' ':(exclude)*.diff'
git submodule status --recursive
```

Revise os arquivos e resolva pendências antes de commitar. Os arquivos de patch/diff podem conter espaços necessários ao formato; não remova indiscriminadamente. Em instalação do zero:

```bash
git commit -m "feat: FoxxDesk 1.5.4 V35.2 unified Smart CI"
git push -u origin rebuild/foxxdesk-1.5.4-v35.2
gh workflow run foxxdesk-build.yml -R MGuimaraesN/FoxxDesk \
  --ref rebuild/foxxdesk-1.5.4-v35.2 \
  -f build_mode=custom -f targets=linux-sciter \
  -f smart_cache=true -f publish_release=false -f upload_artifact=true
```

Para atualizar uma branch existente, substitua `rebuild/foxxdesk-1.5.4-v35.2` pelo nome dela. O workflow precisa existir na branch padrão para disparo manual pelo GitHub. Não faça merge antes de revisar a branch. Use o modo full sem cache inteligente para publicar uma prerelease, depois da homologação. O primeiro build com imagens novas pode demorar mais.

## Conteúdo e validação

- `FOXXDESK_V35_1.md`: documentação do rebranding original.
- `FOXXDESK_V35_2_SMART_CI.md`: detalhes técnicos, limitações e modos do CI Hotfix.
- `scripts/install_foxxdesk.py`: novo ponto de entrada unificado.
- Demais scripts e ícone: preservados dos dois ZIPs anteriores.

Validação deste pacote: 20 testes unitários do Smart CI passaram. Aplicação combinada e dry-run sobre o ZIP upstream 1.5.4 com fixture sintética de configuração do hbb_common passaram; a aplicação em fixture Git retornou 2 como esperado ao detectar alteração do submódulo, sem impedir o Hotfix. Reaplicação do CI sem alterações e leitura de sintaxe YAML dos workflows passaram. O fixture NÃO é o submódulo oficial e não acompanha o ZIP. Nenhum build real, push ou publicação foi feito. Os avisos WiX e as demais limitações da documentação original permanecem; homologar em todos os runners antes de distribuir. O SBOM permanece como artefato interno, não como asset de release. A limpeza automática de imagens e o scanner de vulnerabilidades continuam pendentes.
