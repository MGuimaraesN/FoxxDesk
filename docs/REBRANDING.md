# Rebrand e atualização do FoxxDesk

O cliente preserva a árvore do RustDesk e mantém as diferenças do FoxxDesk no Git. O merge traz arquivos novos, alterações e exclusões. O script local atua sobre o resultado desse merge. Uma extração isolada do RustDesk não contém o site, o perfil, as traduções personalizadas nem o fork de conexão.

## Verificar ou aplicar a identidade

Na raiz do checkout com o submódulo inicializado, use Python 3.11 ou mais recente com Pillow. O arquivo de requisitos fixa o wheel do Python 3.12 para Linux x86-64 usado no CI. Em outras plataformas, use a mesma versão do Pillow e confira o diff das imagens.

```sh
python -m pip install --only-binary=:all: --require-hashes -r scripts/rebrand_requirements.txt
python scripts/apply_foxxdesk_rebrand.py --dry-run
python scripts/apply_foxxdesk_rebrand.py --in-place
git diff --stat
python scripts/apply_foxxdesk_rebrand.py --in-place
```

A prévia lista os caminhos sem alterar o checkout. A segunda aplicação deve indicar zero arquivos. O script aceita apenas campos de identidade conhecidos, confere os identificadores, o bloqueio de atualização upstream e as traduções institucionais, e calcula os ícones versionados a partir de `res/icon.png`. Um conflito ou uma configuração inesperada interrompe a validação antes das gravações. O script não atualiza versões, resolve conflitos ou grava no Git. Ele prepara os arquivos e cópias dos originais em um diretório temporário do checkout, preserva as permissões e substitui cada destino atomicamente. Se uma substituição falhar, tenta restaurar as anteriores. Uma queda de energia pode interromper o lote entre arquivos. Confira o diff e execute a prévia de novo antes de continuar.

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
