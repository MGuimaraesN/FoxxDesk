# Rebrand e atualização do FoxxDesk

O rebrand prepara os dois componentes a partir de um delta revisado do cliente e de um commit fixado no fork de `hbb_common`. Use Python 3.11 ou superior e Git. A configuração de versão, identidade, repositório e commits está em [foxxdesk.toml](../foxxdesk.toml).

## Preparar a 1.5.5

Execute os comandos a partir de um checkout que tenha o rebrand do FoxxDesk e acesso público aos commits registrados.

```bash
python3 scripts/apply_foxxdesk_rebrand.py --archive /caminho/rustdesk-1.5.5.zip --target /caminho/foxxdesk-1.5.5 --dry-run --verbose
python3 scripts/apply_foxxdesk_rebrand.py --archive /caminho/rustdesk-1.5.5.zip --target /caminho/foxxdesk-1.5.5 --apply --yes
python3 scripts/apply_foxxdesk_rebrand.py --target /caminho/foxxdesk-1.5.5 --dry-run
```

O caminho de saída do ZIP deve estar livre. O dry-run usa um diretório temporário e compara os arquivos do ZIP com os blobs da tag oficial, incluindo arquivos que o delta preserva. O script valida o gitlink do upstream, a origem de `hbb_common` e o gitlink da revisão FoxxDesk antes de aplicar. A árvore de saída inclui o código-fonte do submódulo, mesmo quando o ZIP original vem com a pasta vazia.

Para aplicar a uma árvore RustDesk existente, use apenas `--target /caminho/rustdesk-1.5.5` e o modo desejado. O script verifica o delta antes de escrever. Para validar o checkout FoxxDesk, execute `git submodule update --init --recursive` e `python3 scripts/apply_foxxdesk_rebrand.py --target . --dry-run`. O alias `scripts/install_foxxdesk.py` aceita os mesmos argumentos na branch 1.5.5.

O [guia self-hosted](SELF-HOSTING.md) cobre a configuração de servidores no cliente. Use `scripts/apply_foxxdesk_icon.py` quando precisar regenerar os ícones. Os parâmetros V35/V36 de reescrita e recuperação de código estão na branch de manutenção 1.5.4.

## Preparar a próxima versão

1. Confirme a revisão da tag RustDesk e leia o gitlink real em `libs/hbb_common`.

   ```bash
   VERSION=1.5.5
   gh api "repos/rustdesk/rustdesk/commits/$VERSION" --jq .sha
   gh api "repos/rustdesk/rustdesk/contents/libs/hbb_common?ref=$VERSION" --jq .sha
   ```

2. No fork [MGuimaraesN/hbb_common](https://github.com/MGuimaraesN/hbb_common), inspecione a faixa entre os dois gitlinks upstream. Use uma branch da nova versão e preserve a configuração de rede e a fronteira de protocolo ao portar a identidade. Verifique a compilação com o lockfile do projeto e publique normalmente a branch do fork.
3. Na branch de integração FoxxDesk, alinhe a versão e a identidade. Atualize o gitlink e o manifesto com o SHA do fork publicado. A branch em `.gitmodules` identifica a linha do fork e o gitlink determina o checkout do CI. Registre o commit do cliente que contém o delta revisado.
4. Aponte `rebrand.reviewed_commit` para esse commit em uma alteração posterior de metadados. Para testar antes de atualizar o padrão, passe o SHA completo do commit revisado com `--source-revision`.

   ```bash
   VERSION=1.5.5
   REVIEWED_SHA="$(git rev-parse HEAD)"
   python3 scripts/apply_foxxdesk_rebrand.py --archive "/caminho/rustdesk-${VERSION}.zip" --target "/caminho/foxxdesk-${VERSION}" --source-revision "$REVIEWED_SHA" --dry-run --verbose
   ```

   Substitua `VERSION` pela versão em revisão e use o checkout que contém o delta e o perfil correspondentes. Após validar o ZIP, repita o comando com `--apply --yes`. Em checkout Git, revise e registre o novo gitlink. A extração do ZIP produz uma árvore completa para compilação.

5. Execute `cargo test --locked -p hbb_common --lib`, a checagem de identidade e JNI e a [auditoria pós-build](ARTIFACT-AUDIT.md) dos alvos afetados.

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
