# Integração SignPath e Authenticode

A preparação segue os [termos da SignPath Foundation](https://signpath.org/terms), a [integração para GitHub](https://docs.signpath.io/trusted-build-systems/github) e a [verificação de origem](https://docs.signpath.io/origin-verification/).

## Configuração após aprovação

1. Vincular o projeto ao repositório `MGuimaraesN/FoxxDesk` no Trusted Build System GitHub.com. Instalar o GitHub App oficial com acesso somente ao repositório necessário, inclusive à auditoria quando exigida pela Fundação. Ativar MFA para todas as contas humanas.
2. Restringir a política de origem à referência protegida aprovada e ao workflow `.github/workflows/foxxdesk-build.yml`. Exigir GitHub-hosted runners, alterações revisadas, sem cache reutilizado pelo build de assinatura, e revisão de alterações de workflow, dependências e submódulos. Exigir aprovação humana de cada solicitação na política SignPath. O usuário técnico do token deve poder submeter à política atribuída e não ter permissão de aprovação.
3. Criar o ambiente GitHub `signpath-windows` com revisores exigidos e referências permitidas. Restringir alterações de workflows e tags de release. Ativar bloqueio de autoaprovação sempre que houver um segundo aprovador autorizado. Com um único mantenedor, validar a regra possível com a Fundação antes de ativar. O secret deve existir somente nesse ambiente.
4. Carregar o modelo [artifact-msi.xml](artifact-msi.xml) na configuração de artefato. Em ambiente aprovado de teste, confirmar o caminho e capitalização do executável interno no WiX e o formato dos campos de versão PE. Confirmar que a configuração assina apenas o executável próprio e o MSI. Verificar o resultado antes de permitir a política de distribuição.
5. Configurar os valores apresentados pelo tenant, sem reutilizar credenciais de RustDesk.

| Tipo e nome | Origem |
| --- | --- |
| Secret de ambiente `SIGNPATH_API_TOKEN` | Token do usuário técnico com permissão de submissão para a política explícita |
| Variável de ambiente `SIGNPATH_ORGANIZATION_ID` | UUID da organização no SignPath |
| Variável de ambiente `SIGNPATH_PROJECT_SLUG` | Slug do projeto |
| Variável de ambiente `SIGNPATH_POLICY_SLUG` | Slug exato da política com aprovação manual |
| Variável de ambiente `SIGNPATH_ARTIFACT_CONFIGURATION_SLUG` | Slug da configuração MSI validada |
| Variável de repositório `FOXXDESK_WINDOWS_CERT_SHA256` | SHA-256 do certificado DER de distribuição autorizado, em 64 caracteres hexadecimais. Validar o valor por canal autorizado antes de configurar ou atualizar |
| Variável de repositório `SIGNPATH_ENABLED` | Definir `true` depois de atender aos requisitos acima |

## Execução de validação

No workflow **FoxxDesk Build**, usar a branch protegida aprovada e os parâmetros `build_mode=custom`, `targets=windows`, `smart_cache=false`, `signpath_msi=true` e `publish_release=false`. A execução precisa ser nova. O job copia os MSIs x64 e ARM64 do próprio run após inspeção estática. O ID do upload é passado diretamente à action oficial fixada por commit. A aprovação ocorre primeiro no ambiente GitHub e, para cada solicitação, no serviço SignPath.

O piloto desabilita o assinador legado durante a compilação. O pacote de saída de validação inclui os dois MSIs e `authenticode.json`. O script verifica o certificado atribuído, o nome do signatário, o timestamp e a cadeia aceita pelo Windows. Os testes e checksums da release precisam usar os bytes após a assinatura. Capturas e logs de instalação de bytes anteriores não servem de evidência para o novo pacote.

## Escopo Windows

| Artefato | Elegibilidade e preparação |
| --- | --- |
| MSI Flutter x64 | Piloto de assinatura interna de `FoxxDesk.exe` e assinatura externa do MSI. Licenças e origem dos drivers e bibliotecas do pacote ainda requerem validação. |
| MSI Flutter ARM64 | Mesmo processo, com extração e teste de instalação em ARM64. Conferir a lista efetiva do pacote. |
| EXE Flutter x64 | A saída é um autoextrator com app e bibliotecas embarcados. Ainda é necessário assinar o payload próprio antes do empacotamento e assinar o wrapper final. |
| EXE Flutter ARM64 | Mesmo requisito, com validação nativa ARM64. |
| EXE Sciter x86 | A saída inclui o runtime Sciter pré-compilado e componentes de display. A elegibilidade ainda precisa ser confirmada. O piloto não o submete. |
| DLLs e auxiliares próprios | `librustdesk.dll` é um nome de compatibilidade do cliente compilado. A DLL de ações WiX é produzida no fluxo do instalador. Cada arquivo precisa de inventário, metadados, proveniência e autorização antes de integrar a allowlist. |
| Componentes de terceiros | O runtime Sciter, Flutter engine, bibliotecas de plugins, drivers e adaptador de impressão seguem sua própria origem e licença. As regras do piloto excluem esses binários da assinatura interna. Preservar bytes e assinaturas originais dos drivers. |

O inventário deve identificar proprietário, revisão, licença e hash de cada insumo. Para o cache e binários de terceiros, use os [requisitos de origem](https://docs.signpath.io/origin-verification/) e os [requisitos de licenciamento](https://signpath.org/terms). A capacidade de redistribuir um componente não comprova que ele se enquadra na assinatura OSS. A liberação exige confirmação específica sobre Sciter, Amyuni e binários de impressão.

Na publicação, o job `authenticode` de [foxxdesk-publish.yml](../../.github/workflows/foxxdesk-publish.yml) verifica cada pacote Windows no Windows: assinatura pública válida, timestamp e o certificado aprovado. O SHA-256 do relatório deve coincidir com o da auditoria estática. Sem `FOXXDESK_WINDOWS_CERT_SHA256` ou se a verificação da assinatura falhar, a release inclui os pacotes aprovados pela auditoria e os identifica como sem Authenticode verificado. O piloto produz evidência de validação, sem anexar arquivos à release. Integrar a assinatura dos EXEs e MSIs no build full quando o escopo estiver aprovado.

## Atribuição após aprovação

Após aprovação oficial e adoção da assinatura, ativar a frase nas páginas inicial, de assinaturas, de downloads e nas notas das releases que utilizem o certificado.

> Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

Exibir o link em inglês como **Code signing policy**. Antes da ativação, a política e as páginas descrevem o estado pendente.

## Referências de implementação

- [Definição da action utilizada](https://github.com/SignPath/github-action-submit-signing-request/blob/a2c5b60d9c75f073142b653c354b632eedce097b/action.yml).
- [Restrições de metadados e assinatura MSI interna](https://docs.signpath.io/artifact-configuration/examples).
- [SignTool e códigos de saída](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool).
