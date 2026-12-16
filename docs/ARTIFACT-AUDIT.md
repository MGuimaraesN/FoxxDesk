# Auditoria pós-build dos pacotes

O workflow de publicação em rascunho baixa os pacotes da execução, inspeciona o conteúdo em runners Linux e macOS e confere o SHA-256 de cada arquivo antes de anexá-lo. Se um pacote obrigatório estiver ausente, não puder ser inspecionado ou reprovar a verificação, o rascunho fica sem os anexos finais. O fluxo não publica definitivamente a release.

```sh
python3 scripts/foxxdesk_artifact_audit.py diretorio-dos-artefatos --output evidencia
```

Use `--platform macOS` no macOS para verificar DMGs com `hdiutil`, `lipo` e `codesign`. Use `--platform other` no Linux para Android, Windows e pacotes Linux. A opção `--full` exige toda a matriz correspondente.

## Evidência exigida de cada formato

| Formato | Verificações automatizadas |
| --- | --- |
| APK | ID, rótulo, versionName, versionCode, CRC, ABIs das bibliotecas ELF e validação com apksigner. Certificado de debug aparece como assinatura pendente para distribuição. |
| EXE e MSI | Máquina PE ou template MSI, nome do produto, empresa, versão e assinatura quando verificável. |
| DEB, RPM e Arch | Metadados, versão, arquitetura declarada e ELF contido no pacote. |
| AppImage | Cabeçalho AppImage, SquashFS, entrada desktop e arquitetura ELF contida. |
| Flatpak | Ref AppStream/Flatpak embutida, arquitetura e binário importado em um OSTree descartável. |
| DMG | Bundle ID, nome, versão, arquitetura Mach-O e verificação de assinatura no macOS. |

Os relatórios JSON e Markdown distinguem checks estáticos de instalação, inicialização e testes funcionais. A matriz final requer evidências extras por arquitetura. O relatório identifica arquivos por nome e hash. Uma aprovação estática não substitui a confirmação visual em execução.

## Referências legítimas

| Ocorrência | Categoria e razão |
| --- | --- |
| RustDesk, Purslane Tech e autores nas licenças e nos avisos | Atribuição legal e procedência do código. |
| `librustdesk`, `ffi.FFI`, `flutter_hbb`, canais internos e chaves de tradução históricas | ABI e compatibilidade com Flutter, JNI e integrações existentes. |
| `RustDeskPrinterDriver` e nomes do driver assinado | Identidade técnica de um componente de terceiros. |
| `github.com/rustdesk/` e `rustdesk.com/docs` | Procedência, documentação de infraestrutura ou confiança restrita do atualizador upstream. |
| `rs-ny.rustdesk.com` e identificadores de servidor herdados | Configuração de rede e compatibilidade, separadas do site institucional. |
| `com.carriez.foxxdesk` | Bundle Apple do FoxxDesk, mantido no macOS para compatibilidade e adotado no alvo iOS. |

Nome antigo em rótulo de produto, pacote Android, editor do instalador, texto institucional ou site oficial é falha de identidade. O scanner procura marcadores indevidos conhecidos em ASCII e UTF-16 e indica padrões de chaves privadas sem imprimir valores. Outros resíduos pedem revisão no contexto do arquivo e da tela.

`status` representa a inspeção estática, usada pelo workflow para decidir se pode anexar os arquivos. `status_final` fica pendente até a revisão de instalação, inicialização, assinatura e testes funcionais. Na publicação, cada pacote aprovado nessa inspeção e na política de assinatura é anexado à release assim que o seu grupo termina; os demais ficam listados como pendentes, com o motivo, nas notas da pré-release.

Para um APK x86-64 de uma execução anterior, o dispatch **FoxxDesk Build** aceita `smoke_run` com o ID da execução e `smoke_platform=android-x86_64`. Nesse modo o workflow só baixa o APK selecionado, inicia um emulador isolado, inspeciona a versão e testa instalação, abertura e desinstalação. A evidência é publicada como artefato de CI.

Os parâmetros `smoke_run` e `smoke_platform` selecionam um candidato Windows ou macOS já gerado. O runner nativo abre o aplicativo, coleta metadados e verifica o MSI ou DMG quando aplicável. Rodadas distintas devem ser usadas para x86, x64 e ARM64 no Windows e para Intel e Apple Silicon no macOS.

O anexo de APKs à release exige a verificação de assinatura e o mesmo certificado de distribuição em todas as ABIs. Os APKs de depuração continuam disponíveis como artefatos da execução para validação.
