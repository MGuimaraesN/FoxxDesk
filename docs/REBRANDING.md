# Rebrand e atualização do FoxxDesk

O script aceita fontes originais compatíveis do RustDesk e árvores com personalização parcial ou completa. Ele calcula as edições em memória e valida o conjunto resultante antes da primeira gravação. A revisão do cliente pode mudar sem alterar o script.

## Preparar uma base original

Use um checkout Git com Python 3.11 ou superior, Pillow e o kit do fork. O kit inclui `scripts/` com [as regras de limpeza](../scripts/foxxdesk_cleanup.py) e os dois arquivos de edições, [foxxdesk.toml](../foxxdesk.toml), `.github/scripts/sign-windows.ps1` e os workflows [de compilação](../.github/workflows/foxxdesk-build.yml) e [de publicação](../.github/workflows/foxxdesk-publish.yml). Inicialize o fork de `libs/hbb_common` na revisão registrada no índice. O script confere o gitlink, os dados de conexão e as portas.

O kit pode acompanhar os arquivos originais do RustDesk, uma árvore parcialmente personalizada ou um checkout do FoxxDesk. Mantenha os arquivos que serão editados sob controle de versão. Inclua `scripts/assets/` ao copiar o kit. A regra `*png` do RustDesk pode ocultar a logo nova no Git. Confira se `scripts/assets/foxxdesk.png` será versionado junto com o kit.

## Verificar ou aplicar a identidade

O arquivo de requisitos fixa o wheel do Python 3.12 para Linux x86-64 usado no CI. Em outras plataformas, use a mesma versão do Pillow e confira o diff das imagens.

```sh
python3 -m pip install --only-binary=:all: --require-hashes -r scripts/rebrand_requirements.txt
python3 scripts/apply_foxxdesk_rebrand.py --dry-run
python3 scripts/apply_foxxdesk_rebrand.py --in-place
git status --short --untracked-files=all
python3 scripts/apply_foxxdesk_rebrand.py --dry-run
```

A prévia mostra as edições, os novos nomes, as remoções e os caminhos preservados. O script calcula o resultado em memória e verifica o conjunto antes de gravar. A segunda aplicação deve indicar zero operações. Ele não altera o índice Git. Revise os pares de caminhos no `git status` e inclua os destinos novos no índice ao preparar o commit. O verificador Android com `--require-tracked` exige essa etapa.

O perfil define os valores de reserva do Gradle. Os demais manifestos de versão precisam estar de acordo com o perfil. A transformação preserva os créditos originais, o nome da biblioteca Rust, as chaves de tradução e os identificadores técnicos. Ela aplica a marca em `powered_by_me` e acrescenta a chave de aviso de instalação onde estiver ausente. A página de download usa as releases do fork. O bloqueio das atualizações oficiais cobre a consulta em segundo plano e os pontos de entrada do atualizador.

## Logo e ícones

A fonte oficial é [scripts/assets/foxxdesk.png](../scripts/assets/foxxdesk.png), um PNG RGBA de 1024 × 1024 pixels. Os dois scripts conferem `[checks].icon_sha256` do perfil antes de gerar os ícones. Se a fonte faltar ou a soma divergir, restaure o arquivo homologado do fork. Não ajuste a soma para aceitar a imagem encontrada em `res/icon.png`.

O rebrand copia os bytes da fonte para `res/icon.png` e gera os demais ícones a partir da mesma imagem. A restauração funciona inclusive quando o índice Git já contém a logo do RustDesk. Arquivos corretos permanecem intactos. Para cada destino diferente, o script compara o caminho e o SHA-256 com [os ícones originais do RustDesk 1.5.5](../scripts/assets/rustdesk-icons.sha256). Uma imagem desconhecida interrompe a operação antes da gravação e o erro indica o caminho para revisão.

Se uma nova versão oficial mudar um ícone, confira a imagem e calcule a soma a partir da referência oficial verificada, por exemplo com `git show "$new:res/icon.png" | sha256sum` após a etapa de integração abaixo. Atualize somente a entrada correspondente no manifesto de ícones do RustDesk. A soma da logo FoxxDesk permanece a mesma.

Para conferir também as exportações opcionais, execute `python3 scripts/apply_foxxdesk_icon.py --dry-run`. A prévia imprime o relatório no terminal sem gravar arquivos. Se a geração falhar, corrija a causa e repita a prévia. A limpeza automática preserva a fonte e o manifesto em `scripts/assets/`.

O gerador independente com `--apply` salva `icon_assets_report.md`. Se o rebrand apontar esse relatório como referência ativa a uma exportação opcional, guarde o relatório fora do checkout e repita a prévia.

## Limpeza automática

As regras operam somente nos caminhos declarados. O prefixo RustDesk por si só não autoriza nenhuma remoção.

| Origem | Destino |
| --- | --- |
| `res/rustdesk.desktop`, `res/rustdesk-link.desktop`, `res/rustdesk.service` | Os mesmos nomes com prefixo `foxxdesk` |
| `flatpak/rustdesk.json`, `flatpak/com.rustdesk.RustDesk.metainfo.xml` | `flatpak/foxxdesk.json`, `flatpak/com.foxxdesk.client.metainfo.xml` |
| 17 classes de `flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/` | `flutter/android/app/src/main/kotlin/com/foxxdesk/` |
| `res/msi/Package/Components/RustDesk.wxs` | `res/msi/Package/Components/FoxxDesk.wxs` |
| `.github/ISSUE_TEMPLATE/bug_report.yaml` | `.github/ISSUE_TEMPLATE/bug_report.yml` |

A origem isolada recebe a transformação e muda de nome. Quando só há o destino, ele passa pelas verificações da identidade. Quando os dois existem, o script compara os conteúdos após a transformação. Cópias equivalentes mantêm o destino. O modelo de issue e os metadados da loja Flatpak têm pares conhecidos com redação própria, identificados pelos dois hashes. Para divergências adicionais, o script usa a tag local oficial da versão do perfil como base comum e combina edições em linhas distintas. Uma alteração sobreposta, a ausência de base comum ou uma referência ativa sem migração interrompe o processo. O script mostra o caminho para revisão e permite repetir a prévia depois da resolução.

Outras regras cobrem os seguintes resíduos.

- Bytecode CPython reconhecido e sem rastreamento em `scripts/__pycache__` e `res/update/__pycache__`, limitado aos módulos do projeto e às ferramentas antigas enumeradas.
- Oito capturas Android em `fastlane/metadata/android/en-US/images/` quando as imagens arquivadas e versionadas em `docs/upstream/rustdesk-android/` têm exatamente os mesmos bytes.
- Exportações opcionais `res/FoxxDesk.png`, `res/FoxxDesk.svg` e `res/foxxdesk-banner.svg` quando não estão versionadas e coincidem byte a byte com o gerador. O banner original versionado fica disponível para futuras integrações. O gerador independente pode exportar novamente as imagens opcionais.
- Diretórios vazios de bytecode, capturas migradas, pacotes Kotlin antigos e os antigos diretórios de raiz `overlay/` e `patches/`. A remoção usa apenas `rmdir`. Arquivos desconhecidos impedem a remoção da pasta.

O arquivo de notarização macOS chamado `rustdesk.json`, o pacote `ffi.FFI`, o mapeador com package `hbb`, os nomes de drivers e a ABI `librustdesk` continuam com seus identificadores técnicos. Um novo arquivo Kotlin fora da lista de classes exige revisão antes de migrar. Não inclua cópias de segurança no commit.

### Recuperação e manutenção das regras

A aplicação verifica as cópias em `.rebrand_backup/<lote>/` antes de remover ou renomear arquivos. O caminho do lote aparece na saída. Um destino sem rastreamento que recebe edições mescladas também é copiado. Cada destino é substituído atomicamente com as permissões originais. Em caso de erro, as operações concluídas são desfeitas na ordem inversa. As cópias persistentes permanecem disponíveis. Uma interrupção de energia ou encerramento forçado pode deixar o lote incompleto. Confira o estado do Git, compare os caminhos com o lote e rode a prévia antes de retomar. A limpeza automática não apaga backups antigos.

Para adicionar uma regra, verifique os consumidores no código, instalação, documentação, scripts, patches e CI. Registre apenas um par explícito em `RENAMES` ou uma condição objetiva em `residuals`. Adicione a transformação de conteúdo e valide o destino. Exercite os casos de origem isolada, destino isolado, duplicação, conflito e falha em uma cópia temporária. Execute `python3 -B -m unittest discover -s scripts -p 'test_*.py'` e confira a segunda aplicação sem operações.

Os arquivos [foxxdesk_workflow.patch](../scripts/foxxdesk_workflow.patch) e [foxxdesk_packages.patch](../scripts/foxxdesk_packages.patch) contêm trechos para o leitor do script. Cada `@@ ... @@` delimita uma edição por seção do workflow ou por caminho. As linhas com `-` e `+` indicam a origem e o destino. O contexto precisa identificar uma única ocorrência. Em uma atualização, preserve os passos novos do upstream e ajuste apenas os trechos incompatíveis. Confira a assinatura opcional, o fallback persistente do Android, os grupos de auditoria dos 26 pacotes e a publicação independente por plataforma. Para homologar, use `build_mode=full`, `publish_release=false` e `signpath_msi=false`.

## Configurar e publicar a conexão do cliente

Edite a seção `[connection]` do [perfil](../foxxdesk.toml). Use somente dados públicos. O perfil vai para o Git e os valores de conexão ficam visíveis no aplicativo compilado. Nunca inclua chaves privadas, senhas ou tokens de API.

| Campo | Valor |
| --- | --- |
| `id_server` | Host do servidor de ID, com porta opcional. |
| `relay_server` | Host do relay, com porta opcional. |
| `api_server` | Origem HTTP ou HTTPS, com porta opcional. Deixe `""` para manter a derivação pelo servidor de ID. |
| `public_key` | Chave pública do servidor, de 32 bytes em Base64. |

Comece com `libs/hbb_common` limpo na revisão registrada no índice do projeto. Execute a prévia e a aplicação acima. O script confere `connection_sha256` sobre `DEFAULT_SETTINGS` e as quatro portas, com finais de linha normalizados. Ele altera apenas as entradas correspondentes em `src/config.rs` e atualiza a soma no TOML no mesmo lote. As portas padrão e a soma do ícone permanecem intactas. Se a verificação inicial falhar, revise o diff antes de continuar.

Se a conexão mudou, publique primeiro a revisão do fork. Confira o remoto `origin` do submódulo e adapte o nome da branch caso use outra branch de manutenção. O envio abaixo também funciona com o submódulo em `detached HEAD`.

```sh
git -C libs/hbb_common remote get-url origin
git -C libs/hbb_common diff -- src/config.rs
git -C libs/hbb_common add -- src/config.rs
git -C libs/hbb_common commit -m "Update public FoxxDesk connection defaults"
git -C libs/hbb_common push origin HEAD:refs/heads/foxxdesk-1.5.5
git -C libs/hbb_common rev-parse HEAD
git -C libs/hbb_common ls-remote origin refs/heads/foxxdesk-1.5.5
```

Confirme que os dois hashes coincidem. Registre a referência do submódulo no projeto principal junto com o perfil antes de iniciar a compilação.

```sh
git add -- libs/hbb_common foxxdesk.toml
git diff --cached --submodule=log -- libs/hbb_common foxxdesk.toml
python scripts/apply_foxxdesk_rebrand.py --dry-run
git commit -m "Pin FoxxDesk connection defaults and submodule revision"
git push
```

## Integrar uma versão oficial

1. Em uma árvore limpa, defina `NEXT` e busque as duas tags no remoto oficial `upstream`. Use a versão do perfil como base.

```sh
PREV=$(python3 -c 'import tomllib; print(tomllib.load(open("foxxdesk.toml", "rb"))["identity"]["version"])')
git fetch upstream \
  "refs/tags/$PREV:refs/upstream/rustdesk/$PREV" \
  "refs/tags/$NEXT:refs/upstream/rustdesk/$NEXT"
old="refs/upstream/rustdesk/$PREV"
new="refs/upstream/rustdesk/$NEXT"
git diff --name-status "$old" "$new"
git diff --submodule=short "$old" "$new" -- libs/hbb_common
```

2. Confira a ancestralidade e integre a nova versão. Se a primeira linha falhar, veja a transição única abaixo.

```sh
git merge-base --is-ancestor "$old" HEAD &&
  git merge --no-ff --no-commit "$new"
```

3. Inspecione `git status` e `git diff --cc`. Em conflitos entre nome e versão, conserve o nome FoxxDesk e adote a nova versão oficial. Revise as mudanças de comportamento no próprio trecho. Não copie um arquivo antigo sobre o novo. Confira principalmente Cargo, Flutter, o fallback de versão do Gradle, RPM, Arch, AppImage e o workflow. Ajuste `version` e `android_build` do perfil aos manifestos já integrados. Confirme que os arquivos novos e removidos pelo upstream chegaram ao merge.

4. Atualize o submódulo separadamente. Compare o gitlink antigo da tag, o gitlink novo e a revisão do fork. Quando a base oficial não mudou e o fork já a contém, mantenha o gitlink do fork. Se a revisão mudou, faça o merge no repositório do submódulo, em uma branch de manutenção criada a partir da revisão anterior do fork. Não execute `git submodule update --remote` para determinar a revisão de distribuição.

```sh
base=$(git rev-parse "$new:libs/hbb_common")
fork=$(git rev-parse HEAD:libs/hbb_common)
git -C libs/hbb_common fetch https://github.com/rustdesk/hbb_common.git "$base"
git -C libs/hbb_common diff --stat "$fork" "$base"
# Na branch de manutenção do fork, quando for necessária uma atualização
git -C libs/hbb_common merge --no-ff "$base"
git -C libs/hbb_common merge-base --is-ancestor "$base" HEAD
git -C libs/hbb_common diff --stat "$base" HEAD
```

Revise os defaults, precedência das opções, chave pública, portas, links e protocolo localmente. Preserve a URL do fork em `.gitmodules`. Publique a revisão homologada no fork antes de referenciá-la no projeto principal e verifique sua disponibilidade com `git ls-remote`. No pai, use `git add libs/hbb_common .gitmodules` para registrar a resolução. Não envie dados privados ou logs de configuração.

5. Marque os outros conflitos resolvidos com `git add` por caminho. Rode a prévia e aplique o rebrand. Se um campo mudou de formato, ajuste a regra correspondente e teste a transformação. O workflow de plataforma é [flutter-build.yml](../.github/workflows/flutter-build.yml). O disparo, a auditoria e a publicação são específicos do fork e ficam em [foxxdesk-build.yml](../.github/workflows/foxxdesk-build.yml) e [foxxdesk-publish.yml](../.github/workflows/foxxdesk-publish.yml).

6. Execute os [testes e builds](BUILDING.md), inclusive `cargo test --locked -p hbb_common`, o workspace, a localização, Flutter com a ponte gerada pelo CI da revisão, os testes Python e o actionlint. Compare `git diff --cached --stat "$new"` e `git diff --cached --submodule=log HEAD`. Preserve os dois pais do merge. Faça o build completo sem publicação, verifique a identidade dos binários, instalação, inicialização, conexão autorizada e assinaturas. Só então siga o [processo de distribuição](MAINTAINING.md#release-process).

### Transição única da base ZIP para o histórico oficial

A branch `vendor/rustdesk` foi importada sem o gitlink. Apenas na primeira integração, se faltar a ancestralidade da 1.5.5, confirme que o único delta entre o commit importado e a tag é `libs/hbb_common`. Revise o delta do fork e registre a **base antiga**. Volte ao passo 2. Nunca use `ours` para incorporar uma versão nova.

```sh
git diff --stat c8fcee54fa301850cbe22190e0c2dc38ba4f67bf b2160e624
git diff --stat "$old" HEAD
git merge --allow-unrelated-histories -s ours c8fcee54fa301850cbe22190e0c2dc38ba4f67bf -m "Record integrated RustDesk 1.5.5 history"
```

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
