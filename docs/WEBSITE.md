# Website do FoxxDesk

O site estático em `site/` tem páginas em inglês e pt-BR. O workflow **FoxxDesk website preview** reúne o código do site, o logotipo e a captura real da compilação Sciter 1.5.5 em um artefato chamado `foxxdesk-website`. Downloads e guias apontam para o GitHub.

## Prévia local

```sh
preview_dir="$(mktemp -d)"
cp -R site/. "$preview_dir/"
mkdir "$preview_dir/assets"
cp res/icon.png "$preview_dir/assets/foxxdesk.png"
cp docs/screenshots/foxxdesk-1.5.5-linux-sciter.png "$preview_dir/assets/foxxdesk-settings.png"
python3 -m http.server --bind 127.0.0.1 --directory "$preview_dir" 8000
```

Abra `http://127.0.0.1:8000/` e `http://127.0.0.1:8000/pt-br/`.

## Hospedagem

HTTPS e redirecionamentos de `desk.foxxs.site` dependem da resolução do domínio. A consulta de DNS durante a preparação retornou `NXDOMAIN`. O artefato pode ser usado em uma hospedagem estática existente ou no GitHub Pages. Para Pages, o administrador do domínio deve verificar a propriedade, configurar o CNAME conforme as instruções do GitHub e conferir HTTPS antes de divulgar o endereço. [Domínio personalizado no GitHub Pages](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site).

O domínio institucional é independente dos serviços de ID, relay, API e atualização. A publicação do site e as alterações externas de DNS ficam com o responsável pela hospedagem.
