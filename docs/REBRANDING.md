# Rebrand e atualização do FoxxDesk

O FoxxDesk acompanha o RustDesk por merge Git. O código de cada release entra pelo ZIP oficial, numa branch que contém apenas esse ZIP, e é mesclado na branch de trabalho. O merge preserva as correções do FoxxDesk, e o script de rebrand aplica a identidade e os patches sobre a árvore resolvida. Nenhum commit de referência fica registrado em configuração.

## Onde fica cada parte

| Parte | Conteúdo |
| --- | --- |
| Branch `vendor/rustdesk` | Apenas o conteúdo do ZIP oficial, um commit `vendor: rustdesk X.Y.Z` por versão, sem alterações do FoxxDesk. A base é a 1.5.5 (`b2160e624`), idêntica à tag `c8fcee54` exceto pelo gitlink do submódulo, que o ZIP não inclui. |
| Arquivos herdados | As alterações do FoxxDesk em Rust, Flutter e recursos ficam no histórico, e o merge as preserva. |
| [overlay/MANIFEST](../overlay/MANIFEST) | Caminhos exclusivos do FoxxDesk: workflows próprios, scripts, site, políticas e documentação. Nenhum deles pode existir no vendor, então o merge nunca grava neles. |
| [patches/series.toml](../patches/series.toml) | Ajustes a arquivos herdados que precisam ficar idênticos ao upstream. Cada patch parte do arquivo intacto (`source`) e grava outro arquivo (`output`). Hoje, `flutter-build.yml` gera `foxxdesk-flutter-build.yml`, o workflow usado pelo FoxxDesk. |
| [foxxdesk.toml](../foxxdesk.toml) | Apenas identidade: nome, IDs, URLs, versão e build Android. |
| Submódulo `libs/hbb_common` | Fork com histórico próprio, atualizado à parte. O vendor não tem gitlink, então o merge principal nunca altera o ponteiro do submódulo. |

Use Python 3.11 ou superior e Git. O passo de ícones usa a versão do Pillow fixada em `scripts/rebrand_requirements.txt` (`python3 -m pip install --require-hashes -r scripts/rebrand_requirements.txt`).

## Alterar o workflow de plataforma

Edite `.github/workflows/foxxdesk-flutter-build.yml` e registre a mudança no patch:

```bash
python3 scripts/apply_foxxdesk_rebrand.py --update-patches
git add .github/workflows/foxxdesk-flutter-build.yml patches/flutter-build-foxxdesk.patch
```

Não edite `.github/workflows/flutter-build.yml`. Ele é o arquivo do RustDesk sem alterações, e o script recusa uma cópia diferente da do vendor.

## Atualizar para uma nova versão do RustDesk

O exemplo usa a 1.5.6. Não comece uma atualização enquanto uma release estiver sendo finalizada.

### 1. Vendor: ZIP oficial (manual)

Extraia o ZIP num worktree separado da branch `vendor/rustdesk`, nunca na branch de trabalho.

```bash
VERSION=1.5.6
curl -fLo "/tmp/rustdesk-$VERSION.zip" "https://github.com/rustdesk/rustdesk/archive/refs/tags/$VERSION.zip"
sha256sum "/tmp/rustdesk-$VERSION.zip"
unzip -l "/tmp/rustdesk-$VERSION.zip" | less        # confira que tudo está sob rustdesk-$VERSION/
mkdir "/tmp/rustdesk-$VERSION" && unzip -q "/tmp/rustdesk-$VERSION.zip" -d "/tmp/rustdesk-$VERSION"

git worktree add ../foxxdesk-vendor vendor/rustdesk
cd ../foxxdesk-vendor
git rm -rq .
cp -a "/tmp/rustdesk-$VERSION/rustdesk-$VERSION/." .
git add -A -f .
git commit -m "vendor: rustdesk $VERSION" -m "Official source ZIP https://github.com/rustdesk/rustdesk/archive/refs/tags/$VERSION.zip
SHA-256 <hash>"
cd - && git worktree remove ../foxxdesk-vendor
git push origin vendor/rustdesk
```

O `-f` do `git add` mantém arquivos do ZIP que o `.gitignore` do upstream cobriria. Se o remote `upstream` estiver disponível, `git fetch upstream tag $VERSION && git diff --stat $VERSION vendor/rustdesk` deve listar apenas a remoção de `libs/hbb_common`.

### 2. hbb_common (manual e separado)

O ZIP não traz o submódulo. Leia o gitlink da tag e atualize o fork [MGuimaraesN/hbb_common](https://github.com/MGuimaraesN/hbb_common), que compartilha o histórico com o upstream:

```bash
UPSTREAM_HBB=$(gh api "repos/rustdesk/rustdesk/contents/libs/hbb_common?ref=$VERSION" --jq .sha)
cd libs/hbb_common
git fetch https://github.com/rustdesk/hbb_common.git "$UPSTREAM_HBB"
git branch -f vendor/hbb_common "$UPSTREAM_HBB"
git switch -c "foxxdesk-$VERSION" origin/foxxdesk-1.5.5
git merge vendor/hbb_common                           # conflitos: resolução manual
cargo test --locked -p hbb_common --lib --manifest-path ../../Cargo.toml
git push origin "foxxdesk-$VERSION" vendor/hbb_common
```

Preserve a configuração de rede e a fronteira de protocolo. Na branch de upgrade do FoxxDesk, o ponteiro do submódulo muda em um passo separado:

```bash
git -C libs/hbb_common switch --detach "foxxdesk-$VERSION"
git config -f .gitmodules submodule.libs/hbb_common.branch "foxxdesk-$VERSION"
git add libs/hbb_common .gitmodules
```

### 3. Merge (manual)

```bash
git switch main && git pull
git switch -c "upgrade/foxxdesk-$VERSION"
git merge vendor/rustdesk
```

O Git mescla por trecho. Onde só o upstream mudou, entra a versão nova; onde só o FoxxDesk mudou, nada muda; mudanças em linhas diferentes do mesmo arquivo são combinadas. Só há conflito onde os dois lados alteraram as mesmas linhas ou linhas adjacentes, como `name` e `version` no início do `Cargo.toml`. Resolva cada conflito à mão, arquivo por arquivo. O script não participa desta etapa.

- `git merge --abort` desfaz o merge inteiro e volta ao estado anterior.
- `flutter-build.yml` nunca entra em conflito, porque não tem alterações do FoxxDesk.
- Se o upstream criar um arquivo num caminho do `overlay/MANIFEST`, o script vai apontar. Decida se o arquivo passa a ser herdado e tire o caminho do manifesto, ou se o arquivo do FoxxDesk muda de lugar.

### 4. Identidade, overlay e patches

Atualize `version` e `android_build` em `foxxdesk.toml` e rode o script na árvore já resolvida:

```bash
python3 scripts/apply_foxxdesk_rebrand.py --in-place
```

1. **Identidade:** grava os valores do `foxxdesk.toml` em Cargo, Cargo.lock, Flutter, Android, iOS, macOS, Windows, Linux e `build.py`, e regenera os ícones a partir de `res/icon.png`.
2. **Overlay:** confere que todo caminho de `overlay/MANIFEST` existe e não aparece no vendor mesclado.
3. **Patches:** confere que cada `source` é idêntico ao vendor e aplica o patch em `output`. Um patch que falha **interrompe a execução** com o arquivo, o motivo e os comandos abaixo. Ele nunca é descartado nem reaplicado automaticamente, porque uma falha de contexto pode ser só deslocamento de linhas.
4. **Validação:** identidade, traduções de `powered_by_me`, submódulo inicializado no gitlink e workflows chamados presentes.

Para portar um patch que falhou, mescle as mudanças do upstream na saída e revise os conflitos:

```bash
git cat-file blob <blob indicado pelo script> > /tmp/foxxdesk-base
git merge-file .github/workflows/foxxdesk-flutter-build.yml /tmp/foxxdesk-base .github/workflows/flutter-build.yml
# resolva os marcadores <<<<<<< e revise o arquivo
python3 scripts/apply_foxxdesk_rebrand.py --update-patches
python3 scripts/apply_foxxdesk_rebrand.py --in-place
```

Para seguir sem aplicar um patch, mude o `status` dele para `"pending-review"` em `patches/series.toml`. O script e o CI emitem um aviso, e o `output` fica como estava até a revisão.

### 5. Registro e PR

```bash
git status
git diff --stat
git diff
git add .
git commit -m "chore: upgrade FoxxDesk to $VERSION"
git push -u origin "upgrade/foxxdesk-$VERSION"
```

Abra o PR para `main` só depois que o gate de CI passar. Mescle com **merge commit**: squash ou rebase descartam a ligação com `vendor/rustdesk`, e o próximo merge fica sem base.

### 6. Gate de CI

O job de qualidade não executa merge nem resolve conflito. Sobre a árvore commitada, com `origin/vendor/rustdesk`, ele roda `apply_foxxdesk_rebrand.py --in-place` duas vezes e falha se alguma execução alterar o checkout. Assim, ele confirma que a identidade, o overlay e os patches estão aplicados, que os patches aplicam ou estão marcados como pendentes, que nenhum caminho do overlay existe no vendor e que a execução é idempotente.

### 7. Relatório de aceite

Ao fim de cada etapa, registre no PR a tabela de arquivos modificados, adicionados e removidos, com uma avaliação:

| Etapa | Comando |
| --- | --- |
| Merge resolvido | `git diff --cached --name-status HEAD` antes do script |
| Identidade, overlay e patches | tabela impressa por `apply_foxxdesk_rebrand.py --in-place` e `git diff --name-status` |
| Resultado | `git diff --name-status HEAD^1 HEAD` (FoxxDesk antes e depois) e `git diff --stat vendor/rustdesk HEAD` (delta FoxxDesk) |

Execute `cargo test --locked -p hbb_common --lib`, a checagem de JNI e a [auditoria pós-build](ARTIFACT-AUDIT.md) dos alvos afetados.

## Referências preservadas

| Ocorrência | Classificação |
| --- | --- |
| RustDesk, Purslane e créditos em licença, fontes, recursos nativos e documentação histórica | Atribuição legal e origem upstream. |
| `hbb_common`, `librustdesk`, `flutter_hbb`, tipos da API, chaves de opções e identificadores de mensagens | Compatibilidade com Rust, Flutter, JNI e protocolo. O ID Android do aplicativo distribuído é `com.foxxdesk`. |
| `com.carriez.foxxdesk` e namespace macOS em `hbb_common` | Identificador do bundle FoxxDesk e compatibilidade de caminhos locais. |
| `RustDeskPrinterDriver`, drivers de display e componentes nativos de terceiros | Origem técnica e preservação das assinaturas e avisos originais. |
| Chave `rustdesk docs home` em mensagens de suporte | Alias de protocolo. Aponta para a documentação FoxxDesk. A chave X11 aponta para o guia upstream. |
| RustDesk Server OSS e Server Pro | Produtos upstream referidos quando o cliente usa serviços compatíveis. |
| `rs-ny.rustdesk.com`, `admin.rustdesk.com` e tipos do verificador de versão RustDesk em `hbb_common` | Suporte upstream e compatibilidade de rede. O verificador automático do aplicativo FoxxDesk está desativado. O domínio do site é separado dos servidores ID, relay e API. |

Referências a `mgnsystems.xyz`, produto RustDesk em metadados de distribuição e `com.carriez.flutter_hbb` como package ID no APK são falhas de identidade. As regras de artefatos ficam no [auditor pós-build](ARTIFACT-AUDIT.md). A revisão de código precisa distinguir mensagens de sessão renderizadas dos nomes de suas chaves.

## Limpeza da branch 1.5.5

- As cinco notas `FOXXDESK_V35*` e `README_FOXXDESK_V3*` foram consolidadas neste guia. O [histórico 1.5.4](https://github.com/MGuimaraesN/FoxxDesk/tree/d3019b6c6a58834d79c2ba80c2f9c2fd5e24ee40) preserva as receitas originais.
- Os patches V36.2 e o injetor V35 de Smart CI só atendiam à árvore antiga. O delta da 1.5.5 preserva as correções de identidade e os workflows já revisados. Saíram `apply_foxxdesk_v36_ui.py`, `foxxdesk_v36_2.py`, `enable_foxxdesk_smart_ci.py` e `foxxdesk_ci_hotfix.py`.
- O wrapper `fix_foxxdesk_windows_flutter_build.py` chamava o helper ativo `fix_generated_bridge_compat.py`. As chamadas do build e do CI usam o helper diretamente.
- O diretório `scripts/android_recovery_1_5_4/` continha 20 arquivos para o recuperador Kotlin antigo, incluindo uma cópia byte a byte da licença da raiz. A compilação 1.5.5 usa a árvore Android versionada. Os testes de JNI e de arquivos ausentes usam essa árvore, e os testes do fallback Gradle foram separados dos patches históricos.
- A [página de publicação do site](WEBSITE.md) reúne a prévia, a hospedagem e a configuração DNS anteriormente divididas entre dois guias.
- Foram preservados os geradores de ícone e bridge, workflows ativos, lockfiles, relatórios de auditoria, traduções e evidências por plataforma. A limpeza não excluiu caches e logs locais ignorados. O inventário de licenças de terceiros continua em [Licenciamento](LICENSING.md).

### Inventário antes e após a revisão

Os tamanhos medem o conteúdo rastreado por `git ls-tree`, sem o histórico Git, superprojeto duplicado, caches ou builds locais. O gitlink conta como um caminho no cliente e o conteúdo do submódulo é medido separadamente.

| Componente | Revisão anterior | Revisão validada |
| --- | --- | --- |
| Cliente FoxxDesk | 1.256 caminhos, 23.017.552 bytes em `05a474003` | 1.232 caminhos, 22.475.543 bytes em `8c2a43e5e` |
| Submódulo | 33 caminhos, 542.206 bytes em `cf7d62d` | 34 caminhos, 543.601 bytes em `0287ec4` |
| Entrada do rebrand | 4.452 linhas | 90 linhas |
| Verificação e aplicação da identidade | 164 linhas | 236 linhas |

Foram excluídos 31 arquivos históricos e um teste foi renomeado para a função que continua ativa. O Git registra as exclusões com `git diff --name-status --diff-filter=D 05a474003..8c2a43e5e`. A reorganização consolidou a manutenção em `docs/` e reuniu o conteúdo público bilíngue em `site/`. Nenhuma dependência de compilação foi removida.

```text
FoxxDesk/
├── docs/                 compilação, self-hosting, auditoria e publicação
├── flutter/              interfaces e empacotamento Flutter
├── libs/
│   └── hbb_common/       submódulo fixado do fork
├── res/                  empacotamento e recursos das plataformas
├── scripts/              rebrand, verificação e tooling de CI
├── site/
│   ├── docs/ e terms/    documentação e termos em inglês
│   └── pt-br/            páginas equivalentes em português
├── src/                  cliente Rust e interface Sciter
└── foxxdesk.toml          identidade e revisões de origem
```

### Validação e impacto

- O fluxo oficial conferiu 1.134 arquivos do ZIP. Passaram dry-run, aplicação e segunda execução, tanto em diretório extraído quanto em checkout Git com o submódulo upstream inicializado. Um ZIP com alteração de conteúdo em README foi recusado antes de criar a saída.
- A auditoria estática de pacotes anteriores aprovou quatro Windows Flutter e um DEB Sciter x86-64. Esses pacotes antecedem o novo gitlink. Recompile as variantes que distribuem o cliente e verifique a navegação de ajuda e metadados antes de homologar seus binários. Para validar o código novo, a CI de qualidade inicializa o submódulo, e os testes da biblioteca usam o lockfile do cliente.
- Em `hbb_common/src/config.rs`, a ajuda geral abre o portal FoxxDesk. O caminho de compatibilidade da chave de ajuda e as rotas de conexão permanecem com o mesmo contrato. Em `src/lang.rs`, dois avisos de serviços upstream agora exibem o nome RustDesk a partir das mesmas chaves de tradução. O restante da aplicação usa as rotas existentes.
- O site reúne documentação, downloads, privacidade, termos e assinatura em 16 páginas estáticas. O artefato de prévia inclui `/docs/` e `/pt-br/docs/` no mesmo diretório de publicação. A [hospedagem e o DNS](WEBSITE.md) controlam a disponibilidade pública.
