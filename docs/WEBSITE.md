# Publicação de desk.foxxs.site

A consulta DNS pública de 14 de dezembro de 2026 retornou `NXDOMAIN` para `desk.foxxs.site`. A zona `foxxs.site` usa Cloudflare. A API do repositório já exibe `https://desk.foxxs.site` como website. A consulta de GitHub Pages retornou HTTP 404. A pasta [site](../site) foi preparada para hospedagem estática e contém as páginas em inglês e português.

## Prévia local

```sh
preview_dir="$(mktemp -d)"
cp -R site/. "$preview_dir/"
mkdir "$preview_dir/assets"
cp res/icon.png "$preview_dir/assets/foxxdesk.png"
cp docs/screenshots/foxxdesk-1.5.5-linux-settings.png "$preview_dir/assets/foxxdesk-settings.png"
python3 -m http.server --bind 127.0.0.1 --directory "$preview_dir" 8000
```

Abra `http://127.0.0.1:8000/` e `http://127.0.0.1:8000/pt-br/`.

## Opção GitHub Pages

1. Depois de integrar e revisar as páginas na branch padrão, selecione **Settings → Pages → Source → GitHub Actions**. Proteja o ambiente `github-pages` para autorizar deploy somente da branch padrão.
2. Em **Settings → Pages** da conta GitHub, adicione o domínio para verificação. Crie o TXT que o GitHub fornecer para o nome exato escolhido. Para verificar `desk.foxxs.site` diretamente na zona `foxxs.site`, o nome relativo esperado é `_github-pages-challenge-mguimaraesn.desk`. Use o valor gerado pelo GitHub. Mantenha a verificação cadastrada.
3. Em **Settings → Pages** do repositório, adicione `desk.foxxs.site` como domínio personalizado. Crie na zona Cloudflare um registro **CNAME**, nome `desk`, destino `mguimaraesn.github.io`, proxy desligado (**DNS only**). Resolva previamente registros conflitantes no mesmo nome. O workflow Actions envia o site pronto. O Pages ignora um arquivo CNAME no artefato quando a publicação usa Actions.
4. Execute **FoxxDesk website preview** na branch padrão com `deploy=true`. O modo padrão gera apenas o artefato `foxxdesk-website`. A habilitação do Pages, a revisão da branch e o DNS dependem da autorização do operador.
5. Aguarde a validação e emissão do certificado. Ative **Enforce HTTPS** e valide a versão HTTPS, o redirecionamento HTTP, o favicon, `robots.txt`, `sitemap.xml` e as páginas `/`, `/docs/`, `/download/`, `/privacy/`, `/terms/`, `/code-signing/`, `/security/` e `/about/`, incluindo as versões em `/pt-br/`.

Documentação oficial para [domínio personalizado](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site), [verificação por TXT](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages) e [HTTPS](https://docs.github.com/en/pages/getting-started-with-github-pages/securing-your-github-pages-site-with-https).

## Hospedagem existente

Se a MGN Systems preferir usar outro host, publique o conteúdo do artefato `foxxdesk-website` na raiz do virtual host. Use o destino DNS indicado por esse provedor, configure o certificado para `desk.foxxs.site` e confirme redirecionamento para HTTPS e respostas 200 das URLs canônicas. O endpoint de ID e relay é independente. Confirme a retenção de logs e os termos do host antes de publicar a política de privacidade.

A página de downloads contém um snapshot estático da pré-release 1.5.4 com tamanhos e SHA-256 vindos da API de releases. Ao atualizar a página, coteje o tag e seus ativos com a API, publique o estado de assinatura efetivamente verificado e mantenha a data de homologação do canal estável coerente com a release.
