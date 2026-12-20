# Auditoria pós-build dos pacotes

O build completo audita os 26 pacotes da mesma execução. Com a publicação habilitada, cada grupo verifica os arquivos e as assinaturas de forma independente. A pré-release lista os pacotes aprovados e as pendências. Os testes de instalação e abertura só aceitam uma execução do mesmo commit.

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
| DMG | Bundle ID, nome, versão, arquitetura do aplicativo e do serviço, assinatura do bundle e avaliação do DMG pelo Gatekeeper. |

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

`status` representa a inspeção estática, usada pelo workflow para decidir se pode anexar os arquivos. `status_final` fica pendente até a revisão de instalação, inicialização, assinatura e testes funcionais. A ausência de assinatura de produção não impede o envio dos pacotes aprovados. As notas da pré-release indicam a assinatura de cada arquivo e o motivo de cada pendência.

Para um APK x86-64 de uma execução anterior, o dispatch **FoxxDesk Build** aceita `smoke_run` com o ID da execução e `smoke_platform=android-x86_64`. Nesse modo o workflow só baixa o APK selecionado, inicia um emulador isolado, inspeciona a versão e testa instalação, abertura e desinstalação. A evidência é publicada como artefato de CI.

Os parâmetros `smoke_run` e `smoke_platform` selecionam um candidato Windows ou macOS já gerado. O runner nativo abre o aplicativo, coleta metadados e verifica o MSI ou DMG quando aplicável. Rodadas distintas devem ser usadas para x86, x64 e ARM64 no Windows e para Intel e Apple Silicon no macOS.

Todo APK precisa passar pelo `apksigner verify`. Os APKs assinados em produção devem usar o mesmo certificado. Na ausência ou falha da assinatura de produção, os APKs por arquitetura e o universal usam a mesma [chave alternativa persistente](MAINTAINING.md#release-process). A troca entre chaves pode exigir a desinstalação do APK anterior.
