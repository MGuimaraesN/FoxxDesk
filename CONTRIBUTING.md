# Contributing to FoxxDesk

English and Brazilian Portuguese are welcome in issues, discussions and pull requests.

## Choose a task

1. Read the [roadmap](ROADMAP.md) and search [existing issues](https://github.com/MGuimaraesN/FoxxDesk/issues).
2. Pick a [good first issue](https://github.com/MGuimaraesN/FoxxDesk/labels/good%20first%20issue) or a [help wanted issue](https://github.com/MGuimaraesN/FoxxDesk/labels/help%20wanted). Comment with the part you can validate.
3. For a substantial change, use [Discussions](https://github.com/MGuimaraesN/FoxxDesk/discussions) to agree on scope and tradeoffs before implementing it. Use [private reporting](SECURITY.md) for vulnerabilities.

## Set up and submit

1. Fork the repository and clone it with `git clone --recurse-submodules URL_OF_YOUR_FORK`. Use the branch or upstream base identified in the issue.
2. Follow [BUILDING.md](docs/BUILDING.md) and [AGENTS.md](AGENTS.md). Keep protocol and platform changes local to the affected path.
3. Add regression tests for a reported bug at the nearest existing test entry point. For UI and platform changes, give the operating system, architecture, build revision, controlling or controlled role, and observed result. Include screenshots or a recording for visible UI changes when possible.
4. Open a pull request with the linked issue, what changed, commands and manual checks performed, untested platforms and known limits. Review the diff for unrelated changes before requesting review.
5. Keep upstream credits and license notices intact. Contributions to the FoxxDesk code are submitted under the project's [AGPL-3.0 license](LICENCE). Identify the origin and license of imported code or assets.

Reusable fixes are candidates for [RustDesk upstream](https://github.com/rustdesk/rustdesk). Keep FoxxDesk branding, package IDs and release automation out of the upstream patch. See the [upstream maintenance process](docs/MAINTAINING.md#upstream-sync).

Follow the [code of conduct](CODE_OF_CONDUCT.md) in every project space.

## Primeira contribuição

Leia o [roadmap](ROADMAP.md), escolha uma [tarefa para iniciantes](https://github.com/MGuimaraesN/FoxxDesk/labels/good%20first%20issue) e diga na issue o que pretende validar. No seu fork, inicialize os submódulos e siga os [comandos de compilação e testes](docs/BUILDING.md). No pull request, descreva o que mudou, os testes executados e o que falta testar. Para melhorias de interface, inclua a versão e capturas de teste sem dados pessoais.
