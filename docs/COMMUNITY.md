# Community and adoption

## Launch copy

Replace the release link with a specific reviewed tag when announcing a new release. Disclose your relationship to the project. Check the community's posting rules and respond to the feedback in the original thread.

### Short social post

**English**

FoxxDesk is an open-source remote desktop client from MGN Systems, based on RustDesk. Preview builds are available for Windows, macOS, Linux and Android. If you self-host, we'd like feedback on the setup guide. [Try FoxxDesk](https://github.com/MGuimaraesN/FoxxDesk).

**Português**

O FoxxDesk é um cliente de acesso remoto open source da MGN Systems, derivado do RustDesk. Há pré-releases para Windows, macOS, Linux e Android. Se você usa servidor próprio, conte como foi a configuração. [Conheça o FoxxDesk](https://github.com/MGuimaraesN/FoxxDesk).

### Reddit

**English — FoxxDesk preview builds and self-hosting feedback**

I maintain FoxxDesk at MGN Systems. It's a RustDesk fork with its own packaging and CI, and we are working on clearer installation and self-hosting documentation in English and Brazilian Portuguese. We'd like feedback from people willing to try a preview on a test device. Which part was hardest to follow when choosing an installer or configuring an ID and relay server? Please leave connection IDs and credentials out of comments. [Repository and downloads](https://github.com/MGuimaraesN/FoxxDesk).

**Português — FoxxDesk e servidor próprio**

Mantenho o FoxxDesk na MGN Systems. É um fork do RustDesk com empacotamento e CI próprios. Estamos organizando a instalação e a configuração de servidor próprio em português e inglês. Se puder testar em um dispositivo de teste, conte onde a escolha do pacote ou o ajuste de rede ficaram difíceis. Oculte IDs e credenciais ao compartilhar detalhes. [Código e downloads](https://github.com/MGuimaraesN/FoxxDesk).

### Hacker News

**Title** — Show HN: FoxxDesk, a RustDesk fork with bilingual self-hosting guides

I maintain FoxxDesk at MGN Systems. It uses RustDesk's remote desktop stack. Our changes so far are in branding, release packaging and platform build tooling, plus a Brazilian Portuguese quick start. Preview builds are on GitHub. I'd value feedback on selecting a package and connecting two clients to a self-hosted RustDesk Server OSS deployment. [Project](https://github.com/MGuimaraesN/FoxxDesk).

**Português — versão para divulgação local**

O FoxxDesk usa o protocolo e os recursos de acesso remoto do RustDesk. Nosso trabalho até aqui está no empacotamento, na identidade visual, na automação de builds e no guia de instalação em português brasileiro. Procuramos pessoas que possam testar a documentação com dois clientes e um servidor próprio. [Projeto](https://github.com/MGuimaraesN/FoxxDesk).

### LinkedIn

**English**

At MGN Systems, we maintain FoxxDesk, a remote desktop client derived from RustDesk. Our open-source work focuses on packaging, builds that contributors can verify and clear instructions for running your own ID and relay server. We welcome feedback from teams testing on Windows, macOS, Linux or Android. The project is AGPL-3.0 and credits the RustDesk contributors whose work it builds on. [Source, releases and contribution guide](https://github.com/MGuimaraesN/FoxxDesk).

**Português**

Na MGN Systems, mantemos o FoxxDesk, cliente de acesso remoto derivado do RustDesk. As prioridades são empacotamento, builds verificáveis e instruções claras para quem opera seu próprio servidor de ID e relay. Se sua equipe puder testar em Windows, macOS, Linux ou Android, compartilhe o que funcionou e o que precisa melhorar. O cliente segue a AGPL-3.0 e mantém os créditos ao RustDesk e a seus colaboradores. [Código, releases e contribuição](https://github.com/MGuimaraesN/FoxxDesk).

## Contributor onboarding

Link each announcement to one usable starting point, such as the quick start or a [good first issue](https://github.com/MGuimaraesN/FoxxDesk/labels/good%20first%20issue). Keep a few well-defined [help wanted issues](https://github.com/MGuimaraesN/FoxxDesk/labels/help%20wanted) with version, scope and acceptance criteria. Close the feedback loop by reporting which changes came from user testing and crediting the contributors who want attribution.

## Metrics

Record a monthly snapshot with the observation dates and definitions below. Use aggregate counts, deduplicate contributors by account and keep raw traffic exports private. Avoid target-setting that rewards duplicate issues, interactions by the project account, artificial downloads or purchased stars.

| Signal | Source and definition |
| --- | --- |
| Release downloads | Use `gh api --paginate repos/MGuimaraesN/FoxxDesk/releases`. Sum `assets[].download_count` for installable packages by tag and platform, and record the delta between snapshots. Track downloads of source, SBOMs and checksums separately. A download is an event, independent of the number of users or installs. |
| Unique visitors and clones | Export Insights → Traffic or query `repos/MGuimaraesN/FoxxDesk/traffic/views` and `repos/MGuimaraesN/FoxxDesk/traffic/clones` with `gh api`. GitHub provides a rolling 14-day window. Export at least weekly and avoid summing daily unique counts as monthly unique people. |
| Stars and forks | Use `gh repo view MGuimaraesN/FoxxDesk --json stargazerCount,forkCount` at each snapshot. Use changes in those counts as interest signals. |
| External contributors and PRs | Review `gh pr list --repo MGuimaraesN/FoxxDesk --state all`. Count distinct external humans and their opened and merged PRs during the period, excluding maintainers, bots and upstream history imports. |
| Real issues | Count actionable user reports and feature requests opened during the period. Track confirmed, resolved and duplicate reports as triage outcomes. |
| Community feedback | Gather recurring themes from Discussions, real issue reports and public announcement threads. Track changes prompted by feedback and link to their public evidence when available. |

Traffic fields and access requirements are documented in [GitHub Insights](https://docs.github.com/en/repositories/viewing-activity-and-data-for-your-repository/viewing-traffic-to-a-repository). Download counts come from the [release assets API](https://docs.github.com/en/rest/releases/assets).

## Public project page

GitHub Pages can host a static bilingual landing page for downloads, setup and real screenshots. The repository and Releases can serve those needs today. A later page can publish an isolated static directory via Actions and link to existing guides. Keep releases and support channels in GitHub as the current sources, and verify the maintainer's DNS before assigning the official domain. [GitHub Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages).

## Repeatable snapshots

Run `python3 scripts/foxxdesk_metrics.py --output-dir "$HOME/foxxdesk-metrics"` with GitHub CLI authenticated. Keep the directory private. The script writes one aggregate snapshot per UTC date and compares cumulative counters with the latest saved snapshot at least 7 and 30 days earlier. Each delta includes the actual dates. GitHub exposes traffic uniques on a rolling 14-day window. The snapshots preserve those values without deriving monthly uniques from overlapping windows.

The [channel-specific launch drafts](marketing/LAUNCH.md) include Reddit, Hacker News, Product Hunt, AlternativeTo, LinkedIn, Dev.to, YouTube and Brazilian software communities.
