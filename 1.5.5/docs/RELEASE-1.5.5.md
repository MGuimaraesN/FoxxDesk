# FoxxDesk 1.5.5

Rascunho para revisão da MGN Systems. Tag prevista `foxxdesk-1.5.5`.

- Integração da base oficial RustDesk 1.5.5, commit `c8fcee54fa301850cbe22190e0c2dc38ba4f67bf`, conferida com o ZIP fornecido.
- Versão do cliente 1.5.5, Android `com.foxxdesk` com versionCode 73 e site institucional `https://desk.foxxs.site`.
- Ajustes no bootstrap ARMv7 Sciter e nos builds Windows e RISC-V. Auditoria pós-build com relatório por pacote.
- Atualizações desta versão são manuais pelas [releases do FoxxDesk](https://github.com/MGuimaraesN/FoxxDesk/releases). O aplicativo desativa a consulta automática ao canal upstream.
- Crédito aos autores do RustDesk e licença AGPL-3.0 preservados.

O [build de validação completo](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49293310607) o [ciclo Android](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49298987981) e o [ciclo Windows/RISC-V](https://github.com/MGuimaraesN/FoxxDesk/actions/runs/49295659234) registram os candidatos e os bloqueadores. Anexos e tag de distribuição dependem da auditoria da matriz, dos testes funcionais possíveis e da validação das assinaturas aplicáveis.

Consulte o [relatório](https://github.com/MGuimaraesN/FoxxDesk/blob/upgrade/foxxdesk-1.5.5/docs/AUDITORIA-1.5.5.md) e a [matriz individual](https://github.com/MGuimaraesN/FoxxDesk/blob/upgrade/foxxdesk-1.5.5/docs/ARTEFATOS-1.5.5.md) para ver as evidências por plataforma.

O código-fonte correspondente, `SHA256SUMS`, o SBOM CycloneDX e as evidências aprovadas são anexados pelo workflow de rascunho. A publicação definitiva depende de aprovação da MGN Systems.

Os pacotes Windows precisam de Authenticode e timestamp verificados antes de serem anexados ao rascunho. Consulte a [política de assinatura de código](../CODE_SIGNING_POLICY.pt-BR.md), a [política de privacidade](../PRIVACY.pt-BR.md) e a [situação da SignPath](signpath/COMPLIANCE_REPORT.md).
