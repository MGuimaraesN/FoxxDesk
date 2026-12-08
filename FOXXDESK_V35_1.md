# FoxxDesk V35.1 — RustDesk 1.5.4

Atualização do script de rebrand para a tag 1.5.4. Use Python 3.11+ e Git. Para gerar os ícones, instale Pillow (`python3 -m pip install Pillow`).

## Instalação

1. Obtenha uma base limpa:
   ```sh
   git clone --branch 1.5.4 --recurse-submodules https://github.com/rustdesk/rustdesk.git FoxxDesk
   cd FoxxDesk
   ```
2. Extraia este pacote na raiz de `FoxxDesk` (mescle `scripts/` e `res/`; `res/icon.png` é a imagem original do seu FoxxDesk).
3. Execute:
   ```sh
   python3 scripts/apply_foxxdesk_rebrand.py --target . --dry-run --apply-icon-assets
   python3 scripts/apply_foxxdesk_rebrand.py --target . --apply --yes --apply-icon-assets
   ```
4. Confira `rebrand_report.md`, `rebrand_v35.log` e `icon_assets_report.md`. Os arquivos existentes alterados pelo rebrand são respaldados em `.rebrand_backup/`. Execute em branch nova, com árvore limpa; revise o diff antes de commitar.

O ZIP oficial de código-fonte não inclui `libs/hbb_common`. O script tenta recuperar o gitlink da tag 1.5.4, não a branch main. Se falhar, interrompe a aplicação normal. A opção `--skip-hbb-common-download` permite somente uma análise offline parcial e retorna erro se o submódulo estiver ausente. Não use essa opção para publicar uma build incompleta.

Atenção: se você usar o clone Git oficial, `libs/hbb_common` é um submódulo. A alteração em `config.rs` precisa ser commitada num fork desse submódulo e o gitlink atualizado no seu repositório, ou o submódulo deve ser incorporado ao seu projeto como código versionado (como no ZIP FoxxDesk enviado). Um commit somente no repositório pai não leva a alteração local ao runner do GitHub Actions. Não publique com o gitlink upstream sem essa etapa.

## Decisões de compatibilidade

- Preservados os nomes internos de bibliotecas/FFI, URLs e branches upstream, nomes e arquivos assinados do driver de impressão e as verificações de segurança upstream.
- O servidor, relay e chave pública do script antigo permanecem como defaults configuráveis, sem ocultar a configuração no menu de rede. Parâmetros `--server`, `--relay`, `--key`, `--homepage` e `--maintainer-email` continuam disponíveis.
- A publicação assinada de updates oficiais RustDesk não é habilitada para o fork. Não publique metadados usando a identidade ou as chaves do upstream. Um serviço de atualizações próprio requer identidade e assinatura próprias e homologação.
- `--profile full` é obrigatório; `--scan-all` e o perfil `safe` não são usados para esta versão, pois não garantem consistência entre arquivos. O script exige a versão 1.5.4. Não o aplique sobre código já modificado pela V34.
- A V35 conserva as verificações de versão, hashes, lockfiles e DRM do CI da 1.5.4. Não renomeia os componentes assinados de terceiros.

## Evidências de validação

Sobre cópia do ZIP RustDesk 1.5.4 enviado, com a imagem original do FoxxDesk:

- Primeira aplicação: 181 entradas alteradas no relatório (inclui geração de 53 assets na etapa de ícones).
- Segunda aplicação: 0 alterações; ambos os comandos retornaram 1 exclusivamente pela ausência do `hbb_common/src/config.rs` no ZIP.
- Validação sintática dos arquivos Python, YAML, TOML e JSON: passou.
- Origens das dependências: preservadas em ambos os Cargo.lock, comparadas com a base enviada.
- Helper FFI: testado com classe FoxxdeskImpl, reaplicação sem duplicação e rejeição de classe desconhecida.
- Patch de configuração: testado em fixture sintética com declarações esperadas e reaplicação; não testado no hbb_common oficial da tag.
- Dry-run: testado sem modificação de Cargo.toml ou criação do serviço no projeto original; apenas relatório salvo.

## Limitações

O ambiente de análise não possui Rust/Flutter e não conseguiu resolver o host GitHub para obter o submódulo. Não houve compilação real, execução do cliente, instalação MSI/DEB/APK/DMG, testes de acesso remoto ou homologação multiplataforma. A bateria completa de testes de atualização upstream não foi concluída. A validação estática não substitui a compilação. Faça o build com os workflows da tag e teste o cliente com o seu servidor antes de distribuir.

## V35.1 — Identidade Android e Linux

- `namespace` e `applicationId` Android: `com.foxxdesk`.
- Manifests main/debug/profile, ação DEBUG_BOOT_COMPLETED e import de RdClipboardManager atualizados.
- Migração física das 17 fontes Kotlin para `com/foxxdesk/`: 16 declarações de pacote migradas, uma (`KeyboardKeyEventMapper.kt`, `package hbb`) preservada.
- Preservados `ffi.FFI`, `Java_ffi_FFI_*`, `hbb` (protobuf), bibliotecas nativas, permissões e mecanismos de assinatura.
- `flutter/linux/CMakeLists.txt`: `APPLICATION_ID` passa a `com.foxxdesk`.
- Links oficiais F-Droid e identidade macOS não alterados nesta migração de pacote. O identificador Android novo corresponde a um aplicativo distinto, sem atualização direta sobre o APK antigo.
- `hbb_common`: mantido o patch V35 em `src/config.rs`, com APP_NAME FoxxDesk e defaults de servidor configuráveis. A constante macOS ORG não é alterada isoladamente porque precisa estar consistente com os caminhos de preferências/serviços do macOS. Não renomear o crate nem os identificadores de protocolo.
- O script agora reporta um submódulo Git com alterações locais como pendência, pois apenas commitar o repositório principal não publica o conteúdo modificado. Não altera automaticamente a URL, o índice ou o histórico Git.

### Persistência no GitHub

Se `git ls-files --stage libs/hbb_common` mostrar modo `160000`, use um fork do hbb_common baseado no gitlink original da tag 1.5.4. Crie uma branch dentro do submódulo, revise e commite suas alterações, publique a branch no fork autorizado, então atualize a URL de `.gitmodules` para esse fork e o gitlink no repositório principal. Não aponte para main upstream nem reutilize a cópia antiga sem revisão. Se preferir versionar o código diretamente (como no FoxxDesk antigo), faça a conversão de submódulo para diretório versionado explicitamente e confira que todos os arquivos necessários são registrados no Git. Em ambos os casos faça um clone novo com `--recurse-submodules` e confira `APP_NAME` e os defaults antes de rodar o CI.

### Evidências específicas V35.1

Sobre o ZIP RustDesk 1.5.4: primeira execução offline 214 entradas alteradas; segunda execução zero alterações. As duas retornaram 1 por falta de `libs/hbb_common/src/config.rs`. Asserções de namespace, applicationId, três manifests XML, ação de boot, import JNI, pacote hbb e ID Linux passaram. O hbb_common exato não pôde ser baixado (DNS GitHub indisponível), e Rust/Flutter não estão instalados. Não houve build Android ou execução real. Não considere o pacote homologado para produção.
