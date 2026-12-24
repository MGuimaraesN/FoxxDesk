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

O banner permanente [res/foxxdesk-banner.svg](../res/foxxdesk-banner.svg) usa a mesma logo transparente, em uma área quadrada de 26 unidades, e letras vetoriais sem fonte externa. Preserva o `viewBox` original. O manifesto reconhece tanto o banner upstream quanto a exportação opcional antiga do FoxxDesk. Um SVG desconhecido interrompe a migração.

## Limpeza automática

As regras operam somente nos caminhos declarados. O prefixo RustDesk por si só não autoriza nenhuma remoção.

| Origem | Destino |
| --- | --- |
| `res/rustdesk.desktop`, `res/rustdesk-link.desktop`, `res/rustdesk.service` | Os mesmos nomes com prefixo `foxxdesk` |
| `flatpak/rustdesk.json`, `flatpak/com.rustdesk.RustDesk.metainfo.xml` | `flatpak/foxxdesk.json`, `flatpak/com.foxxdesk.client.metainfo.xml` |
| `res/rustdesk-banner.svg` | `res/foxxdesk-banner.svg`, gerado com a logo oficial |
| 17 classes de `flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/` | `flutter/android/app/src/main/kotlin/com/foxxdesk/` |
| `res/msi/Package/Components/RustDesk.wxs` | `res/msi/Package/Components/FoxxDesk.wxs` |
| `.github/ISSUE_TEMPLATE/bug_report.yaml` | `.github/ISSUE_TEMPLATE/bug_report.yml` |

A origem isolada recebe a transformação e muda de nome. Quando só há o destino, ele passa pelas verificações da identidade. Quando os dois existem, o script compara os conteúdos após a transformação. Cópias equivalentes mantêm o destino. O modelo de issue e os metadados da loja Flatpak têm pares conhecidos com redação própria, identificados pelos dois hashes. Para divergências adicionais, o script usa a tag local oficial da versão do perfil como base comum e combina edições em linhas distintas. Uma alteração sobreposta, a ausência de base comum ou uma referência ativa sem migração interrompe o processo. O script mostra o caminho para revisão e permite repetir a prévia depois da resolução.

Outras regras cobrem os seguintes resíduos.

- Bytecode CPython reconhecido e sem rastreamento em `scripts/__pycache__` e `res/update/__pycache__`, limitado aos módulos do projeto e às ferramentas antigas enumeradas.
- Oito capturas Android em `fastlane/metadata/android/en-US/images/` quando as imagens arquivadas e versionadas em `docs/upstream/rustdesk-android/` têm exatamente os mesmos bytes.
- Exportações opcionais `res/FoxxDesk.png` e `res/FoxxDesk.svg` quando não estão versionadas e coincidem byte a byte com o gerador. O gerador independente pode exportar novamente as imagens opcionais.
- Diretórios vazios de bytecode, capturas migradas, pacotes Kotlin antigos e os antigos diretórios de raiz `overlay/` e `patches/`. A remoção usa apenas `rmdir`. Arquivos desconhecidos impedem a remoção da pasta.

O pacote `ffi.FFI`, o mapeador com package `hbb`, os nomes de drivers e a ABI `librustdesk` continuam com seus identificadores técnicos. Um novo arquivo Kotlin fora da lista de classes exige revisão antes de migrar. Não inclua cópias de segurança no commit.

### Recuperação e manutenção das regras

A aplicação verifica as cópias em `.rebrand_backup/<lote>/` antes de remover ou renomear arquivos. O caminho do lote aparece na saída. Um destino sem rastreamento que recebe edições mescladas também é copiado. Cada destino é substituído atomicamente com as permissões originais. Em caso de erro, as operações concluídas são desfeitas na ordem inversa. As cópias persistentes permanecem disponíveis. Uma interrupção de energia ou encerramento forçado pode deixar o lote incompleto. Confira o estado do Git, compare os caminhos com o lote e rode a prévia antes de retomar. A limpeza automática não apaga backups antigos.

Para adicionar uma regra, verifique os consumidores no código, instalação, documentação, scripts, patches e CI. Registre apenas um par explícito em `RENAMES` ou uma condição objetiva em `residuals`. Adicione a transformação de conteúdo e valide o destino. Exercite os casos de origem isolada, destino isolado, duplicação, conflito e falha em uma cópia temporária. Execute `python3 -B -m unittest discover -s scripts -p 'test_*.py'` e confira a segunda aplicação sem operações.

Os arquivos [foxxdesk_workflow.patch](../scripts/foxxdesk_workflow.patch) e [foxxdesk_packages.patch](../scripts/foxxdesk_packages.patch) contêm trechos para o leitor do script. Cada `@@ ... @@` delimita uma edição por seção do workflow ou por caminho. As linhas com `-` e `+` indicam a origem e o destino. O contexto precisa identificar uma única ocorrência. Em uma atualização, preserve os passos novos do upstream e ajuste apenas os trechos incompatíveis. Confira a assinatura opcional, o fallback persistente do Android, os grupos de auditoria dos 26 pacotes e a publicação independente por plataforma. Para homologar, use `build_mode=full`, `publish_release=false` e `signpath_msi=false`.

## Impressão no Windows

### Seleção no perfil

A fila e a porta são **FoxxDesk Printer**. A distribuição usa `drivers/FoxxDeskPrinterDriver/`. Altere somente `mode` na seção `[printer]` de [foxxdesk.toml](../foxxdesk.toml). Perfis antigos sem essa seção continuam no modo original.

| Modo | INF e modelo | Uso |
| --- | --- | --- |
| `original` | `RustDeskPrinterDriver.inf` e `RustDesk v4 Printer Driver` | Padrão. Mantém o pacote assinado e a matriz de produção. |
| `custom` | `FoxxDeskPrinterDriver.inf` e `FoxxDesk v4 Printer Driver` | Laboratório Windows x64. O catálogo novo não está assinado e a instalação do driver não está homologada. |

Após mudar o perfil ou incorporar o upstream, use os comandos habituais.

```sh
python3 scripts/apply_foxxdesk_rebrand.py --dry-run
python3 scripts/apply_foxxdesk_rebrand.py --in-place
python3 scripts/apply_foxxdesk_rebrand.py --dry-run
```

O rebrand sincroniza os consumidores Rust e C++, a opção no MSI e as etapas de empacotamento do Windows. A prévia não baixa binários nem executa o WDK. Os ZIPs são insumos de compilação. A preparação automática ocorre no workflow, depois de compilar o cliente e antes de criar EXE e MSI. Para testar, use `build_mode=custom`, `targets=windows`, `publish_release=false` e `signpath_msi=false`. O modo de seleção de plataformas do workflow é independente do campo `printer.mode`.

Com `printer.mode = "custom"`, os instaladores Flutter recebem o sufixo `-experimental` e ficam no artefato `foxxdesk-experimental-windows-flutter-x86_64`. Use a auditoria na mesma revisão e modo. O artefato fica fora dos padrões de publicação e da coleta de MSIs para o SignPath. O rebrand volta a produzir o workflow normal ao restaurar `mode = "original"`. Use uma saída de build limpa a cada troca.

### Conteúdo experimental

O [preparador do driver](../scripts/foxxdesk_printer.py) confere o SHA-256 do ZIP e deriva apenas INF, INI, GPD, XML e a cópia binária da DLL. A versão do pacote experimental é `1.5.5.0`, com data de 21/12/2026. O fabricante e o provedor declarados são MGN Systems. O nome da seção de modelos é `FoxxDeskPrinterDriver`. O INF e o manifesto usam o mesmo `PrinterDriverID` exclusivo, `{3BD2D8EE-4C8F-526A-8F9C-EC724BBB6342}`, para evitar declarar compatibilidade de compartilhamento com o driver anterior. A fila virtual não reivindica os IDs USB e WSD do fornecedor. Permanecem os GUIDs da classe de impressora, do filtro COM e das interfaces de fluxo XPS. A compatibilidade de compartilhamento ainda precisa ser testada após certificação. Consulte os [conceitos de configuração v4](https://learn.microsoft.com/en-us/windows-hardware/drivers/print/v4-driver-setup-concepts).

O INF referencia `FoxxDeskPrinterDriver-manifest.ini`, `FoxxDeskPrinterDriver.gpd`, `FoxxDeskPrinterDriverRenderFilter-PipelineConfig.xml` e `FoxxDeskPrinterDriverRenderFilter.dll`. O XML identifica o filtro e a DLL pelo novo nome. A DLL preserva todos os bytes, incluindo nomes internos, descrição XPS, versões, avisos legais e assinatura do fornecedor. O adaptador permanece ao lado do executável. Não foi localizada uma licença específica que permita reconstruir o filtro a partir de fontes públicas. Confirmar os direitos de distribuição antes de qualquer uso comercial.

No Windows, o preparador obtém o [WDK x64 via NuGet](https://learn.microsoft.com/windows-hardware/drivers/install-the-wdk-using-nuget) 10.0.26100.6584 com hash fixado. Executa `InfVerif /h` e `Inf2Cat` em uma pasta temporária e só entrega a pasta após verificar o conjunto de seis arquivos. Não copia o CAT anterior. Para reproduzir a etapa isolada em uma árvore personalizada no Windows, coloque o ZIP original verificado na raiz, crie a pasta vazia `foxxdesk/drivers` e execute `python scripts/foxxdesk_printer.py prepare`. Uma saída existente é preservada e causa erro. A auditoria verifica nomes e resumos no catálogo gerado. Isso não comprova uma assinatura nem certificação.

### Pacote original

O [pacote oficial do RustDesk](https://github.com/rustdesk/hbb_common/releases/tag/driver) usado pela base 1.5.5 é o v4 1.4, com `DriverVer = 07/26/2025,8.42.23.206`. O INF declara `NTamd64`. A matriz também produz aplicativos ARM64, mas esse INF não declara suporte nativo a ARM64. O adaptador é distribuído em um ZIP separado, ao lado do executável após a extração.

| Arquivo oficial | SHA-256 fixado no workflow |
| --- | --- |
| `rustdesk_printer_driver_v4-1.4.zip` | `c4cf4d3b48c4d9079b243edc43bb1db03b076282bc259c9f49883e9db20fa8b5` |
| `printer_driver_adapter.zip` | `e90e5d52c8807b4c6293c78a52479338715e0bf396b1b34802777b8c452e6781` |

Antes de distribuir, compare as somas com `Get-FileHash -Algorithm SHA256`. Preserve cada byte do diretório assinado. Na pasta do driver instalado, use o SignTool do Windows SDK para verificar todos os membros. O nome do catálogo no INF difere em maiúsculas e minúsculas do arquivo no ZIP. A verificação usa o nome efetivo no Windows.

```powershell
Get-AuthenticodeSignature .\rustdeskprinterdriver.cat, .\RustDeskPrinterDriverRenderFilter.dll
Get-ChildItem -File | Where-Object Extension -ne '.cat' | ForEach-Object {
    signtool verify /pa /c rustdeskprinterdriver.cat $_.Name
    if ($LASTEXITCODE) { throw "Falha de catálogo em $($_.Name)" }
}
Get-Printer -Name 'FoxxDesk Printer' | Select-Object Name, DriverName, PortName
```

Valide em máquinas descartáveis com Windows 10 e 11 x64. Teste a instalação com `INSTALLPRINTER=1`, a atualização a partir do MSI anterior, a impressão de uma página em sessão autorizada e a desinstalação seguida de reinstalação. Confira o documento no destino e o estado das outras filas. A remoção da fila exige correspondência de nome, porta e modelo. O Windows pode manter um driver em uso. Não force a exclusão de um pacote compartilhado.

### Diagnóstico da impressão e limites de renomeação

Uma fila instalada confirma o registro no spooler. Para transmitir um documento, o processo servidor também precisa inicializar `printer_driver_adapter.dll` ao lado do executável. Se `init` devolver um valor diferente de zero, [o cliente registra o código](../src/server/printer_service.rs) e [o servidor não inicia o serviço de impressão](../src/server.rs). O código do adaptador é distinto do HRESULT de uma verificação do Windows.

No teste x64 da versão 1.5.5, [o rastreamento de inicialização](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/50884327801) mostrou o adaptador chamando [WinVerifyTrust](https://learn.microsoft.com/en-us/windows/win32/api/wintrust/nf-wintrust-winverifytrust) sobre o **executável instalado**. Em `FoxxDesk.exe` sem assinatura, a verificação devolveu `0x800B0100` (`TRUST_E_NOSIGNATURE`) e `init` devolveu 1. No executável oficial do RustDesk ambos devolveram 0. [Trocar somente o adaptador pelo assinado](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/50883183519) não resolveu a falha do FoxxDesk.

Confira `Get-AuthenticodeSignature "$env:ProgramFiles\FoxxDesk\FoxxDesk.exe"` e a assinatura da DLL separadamente. Verifique o log do servidor, o canal CodeIntegrity/Operational e os eventos de PrintService. Confirme com o fornecedor quais editores e clientes derivados são aceitos. Quando houver autorização e certificado adequado, valide o EXE interno assinado antes do empacotamento e novamente após a instalação. A assinatura do MSI externo por si só não assina o EXE. Repita o teste de envio e recebimento em sessão autorizada. A compilação e publicação opcionais permanecem independentes dessa homologação.

Nos [testes de renomeação](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/50882782148), a troca isolada do nome do INF conservou o conteúdo e permitiu instalar a fila. O [teste com PDF](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/50884191209) funcionou no cliente oficial com esse INF. O FoxxDesk não transmitiu a impressão com nenhum dos dois nomes. Os runners de servidor indicaram modo de teste de assinatura ativo na imagem. Em produção, mantenha os seis nomes originais até a certificação e os testes em Windows 10 e 11 x64.

Renomear os seis arquivos sem editar o INF quebra `CatalogFile`, `DriverFiles` e `SourceDisksFiles`. Corrigir essas referências, `DataFile` no INI, `GPDFileName` no GPD e `Filter dll` no XML muda quatro hashes protegidos pelo [catálogo](https://learn.microsoft.com/en-us/windows-hardware/drivers/install/catalog-files). O Windows rejeitou com `0x800F024B` a experiência anterior que mantinha o CAT original. O modo personalizado atual gera `foxxdeskprinterdriver.cat` a partir dos cinco arquivos finais.

### Assinatura e certificação pendentes

A etapa de assinatura opcional do aplicativo atua sobre a pasta de distribuição antes do empacotamento. O provedor existente só deve assinar componentes autorizados. Até obter a certificação, o filtro de terceiros fica fora da assinatura do cliente. O [piloto SignPath](signpath/INTEGRATION.md) continua restrito aos dois MSIs originais. O [suporte da plataforma a PE, CAT e CAB](https://docs.signpath.io/artifact-configuration/reference) não confirma permissão na conta do projeto. Não submeter o pacote experimental pelo piloto.

Antes da produção, confirmar a política de assinatura do EXE interno. Assinar os componentes próprios autorizados antes de gerar o CAT. Encaminhar o pacote e as evidências HLK à Microsoft conforme o procedimento abaixo. A submissão externa é manual. Preservar o pacote devolvido, conferir a aprovação e fixar seu hash em revisão de código. Não executar Inf2Cat sobre os arquivos devolvidos.

Com o perfil personalizado e a pasta `foxxdesk` contendo o EXE e adaptador assinados e o driver devolvido, executar `python scripts/foxxdesk_printer.py verify-signed` com o SignTool do SDK no PATH. A verificação exige assinaturas do aplicativo e adaptador, política de driver para o catálogo e correspondência de cada membro. Também conferir os certificados aprovados e as evidências do Partner Center. Esse comando não libera a publicação. Depois da homologação, substituir a preparação experimental pelo consumo do pacote certificado, atualizar a política de publicação e a auditoria, empacotar, assinar o instalador final e validar a instalação e a transmissão real de PDF.

1. **Confirmar a origem e os direitos.** A [integração do cliente](https://github.com/rustdesk/rustdesk/tree/1.5.5/libs/remote_printer) está no repositório RustDesk, sob [AGPL v3](https://github.com/rustdesk/rustdesk/blob/1.5.5/LICENCE). A release do driver disponibiliza binários. Não foi possível confirmar um repositório público oficial nem uma licença específica para o código do filtro e do adaptador. Obter do mantenedor o código correspondente à versão distribuída, as dependências e a autorização de modificação e redistribuição antes da distribuição de um pacote derivado.
2. **Preparar uma compilação própria.** Validar a solução do fornecedor com MSBuild, C++ e um par compatível de [Windows SDK e WDK](https://learn.microsoft.com/en-us/windows-hardware/drivers/other-wdk-downloads), por exemplo Visual Studio 2022 e os kits 26100. Separar arquiteturas e validar a interface com o adaptador. Os requisitos exatos de compilação dependem das fontes.
3. **Revisar a identidade experimental.** No projeto próprio `FoxxDeskPrinterDriver`, validar `FoxxDeskPrinterDriver.inf` com fabricante e provedor MGN Systems quando aplicável, modelo `FoxxDesk v4 Printer Driver`, IDs próprios, classe Printer, arquiteturas, `DriverVer`, arquivos, serviços e `CatalogFile=foxxdeskprinterdriver.cat`. Atualizar manifesto, GPD e configuração do filtro conforme o [modelo v4](https://learn.microsoft.com/en-us/windows-hardware/drivers/print/v4-driver-setup-concepts). Manter a fila `FoxxDesk Printer`.
4. **Validar e gerar o catálogo.** Executar InfVerif sobre o novo INF. Finalizar os binários e usar [Inf2Cat](https://learn.microsoft.com/en-us/windows-hardware/drivers/devtest/inf2cat) com `/driver:<pasta>` e `/os:<alvos>` segundo o WDK. Regerar o CAT se qualquer arquivo referenciado mudar. A assinatura do catálogo original cobre exclusivamente o pacote original.
5. **Confirmar elegibilidade antes de contratar serviços.** Desde 15/01/2026, a Microsoft submete novos drivers legados de impressão a revisão manual. Para Windows 11+, justificar a exceção aplicável com `DriverException.json`. Verificar com a Microsoft se o caso de impressora virtual sem suporte a Mopria se enquadra. Consultar o [processo de exceção](https://learn.microsoft.com/en-us/windows-hardware/drivers/print/legacy-printer-driver-submission-process) e o [calendário de suporte](https://learn.microsoft.com/en-us/windows-hardware/drivers/print/end-of-servicing-plan-for-third-party-printer-drivers-on-windows). A distribuição em instalador próprio é distinta da publicação no Windows Update.
6. **Homologar para produção.** Para certificação Microsoft, cadastrar a organização no Partner Center Hardware, confirmar os [certificados aceitos e requisitos de EV](https://learn.microsoft.com/en-us/windows-hardware/drivers/dashboard/code-signing-reqs), executar os testes HLK aplicáveis e enviar o pacote HLKX assinado pelo WHCP para análise. Colocar a justificativa em Supplemental. A [atestação para testes](https://learn.microsoft.com/en-us/windows-hardware/drivers/dashboard/driver-signing-offerings) não confere certificação. O [SignPath](https://docs.signpath.io/artifact-configuration/reference) oferece suporte a CAT e CAB. Confirmar suporte contratual, custódia de chaves e política para drivers. A aprovação atual para MSI não autoriza assinar o driver nem substitui a análise da Microsoft.
7. **Orçar e distribuir.** Prever licenciamento de código, certificado e renovação, proteção de chave ou serviço de assinatura, laboratório HLK, testes por arquitetura e manutenção. Valores dependem de cotação. Após aprovação, validar a cadeia, o carimbo de tempo e cada membro do catálogo devolvido. Publicar pacote versionado com SHA-256 fixado, trocar em conjunto as referências Rust, MSI, distribuição e auditoria, testar coexistência e reversão. Até lá, a compilação e a publicação dos aplicativos continuam independentes desse projeto.

## Credencial de notarização

Em `flutter-build.yml` e `playground.yml`, a ação de importação decodifica `MACOS_NOTARIZE_JSON` em `$GITHUB_WORKSPACE/foxxdesk.json`. O comando `rcodesign notary-submit` lê esse arquivo. A etapa de limpeza usa `always()` após a tentativa de assinatura, inclusive em falhas da importação ou notarização. O caminho na raiz é ignorado pelo Git e fica fora dos caminhos dos artefatos. Não incluir a raiz do checkout em uploads. O manifesto versionado `flatpak/foxxdesk.json` é independente. Sem certificado, o fluxo de coleta preserva o DMG original.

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
