# Política de assinatura de código

[English](CODE_SIGNING_POLICY.md) · [Política pública](https://desk.foxxs.site/pt-br/code-signing/) · [Política de privacidade](PRIVACY.pt-BR.md)

O FoxxDesk é mantido pela MGN Systems. A integração com a SignPath Foundation está preparada para validação e aguarda análise de elegibilidade, aprovação e configuração. Os arquivos Windows publicados na pré-release 1.5.4 foram examinados e estão sem assinatura.

| Papel | Mantenedor designado | Responsabilidade |
| --- | --- | --- |
| Autores | Matheus Guimarães ([MGuimaraesN](https://github.com/MGuimaraesN)) | Manter o código, as definições de build e as revisões fixadas das dependências. |
| Revisores | Matheus Guimarães | Revisar contribuições externas, alterações em relação ao upstream e mudanças de CI, empacotamento e submódulos. |
| Aprovadores | Matheus Guimarães | Revisar a origem e a validação, aprovar manualmente cada solicitação de assinatura e aprovar a distribuição em uma etapa separada. |

Uma pessoa assume os papéis atualmente. A política exige MFA no GitHub e na SignPath. Ainda é preciso confirmar sua aplicação, as regras de revisão da referência utilizada para distribuição e a aceitação desse modelo de manutenção.

## Compilação e verificação

1. Compilar o commit revisado, com o submódulo fixado, em runners hospedados pelo GitHub. Registrar execução, commit e tag. Em candidatos à distribuição, desativar o cache de release.
2. Revisar identidade, origem e licenças dos componentes, resultados de testes e comportamento dos instaladores. Submeter apenas os artefatos do projeto permitidos pela política de assinatura. Preservar as assinaturas e os arquivos dos drivers de terceiros.
3. Enviar o artefato imutável do GitHub Actions produzido na mesma execução. Cada solicitação exige aprovação na SignPath. Para MSI, assinar o executável próprio aprovado antes de assinar o instalador. Para distribuir um pacote portátil, assinar primeiro os executáveis próprios incluídos nele.
4. Verificar Authenticode, identidade do certificado, cadeia de confiança e timestamp no Windows. Inspecionar os metadados e calcular SHA-256 a partir dos arquivos assinados. Vincular os relatórios e os testes ao hash do pacote.
5. Após aprovação humana, disponibilizar o código-fonte correspondente, pacotes auditados, SBOM, manifesto SHA-256 e notas.

A árvore Git do cliente fixa a revisão do `hbb_common`. A auditoria registra tanto a base RustDesk quanto o commit do fork FoxxDesk. Antes de aprovar os artefatos assinados, revise o delta do submódulo com o cliente e as definições de compilação. [Verificação de origem](docs/REBRANDING.md)

No Windows, use `Get-AuthenticodeSignature -LiteralPath .\foxxdesk-pacote.exe` e confira a identidade do certificado nas notas da release. Compare o hash com `Get-FileHash -Algorithm SHA256 -LiteralPath .\foxxdesk-pacote.exe`. Uma assinatura Authenticode ajuda a verificar origem e integridade. O Windows ainda pode exibir alertas de reputação.

## Resposta a incidentes

Comunique uso indevido da assinatura, suspeita de credenciais comprometidas ou instalador inseguro por [reporte privado](SECURITY.md). O mantenedor revisará execuções e hashes, suspenderá a assinatura e a distribuição afetadas, revogará os tokens e coordenará a revogação do certificado com o emissor ou a SignPath quando aplicável. A comunicação aos usuários informa as versões, hashes e passos para recuperação quando a divulgação for apropriada.

O [guia de integração](docs/signpath/INTEGRATION.md) registra a atribuição a ser ativada após aprovação oficial e validação da distribuição.
