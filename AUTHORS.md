# Authors and upstream

**MGN Systems** maintains FoxxDesk. The GitHub repository is maintained under [MGuimaraesN](https://github.com/MGuimaraesN). The source history records the authors and co-authors of individual changes.

FoxxDesk is derived from [RustDesk](https://github.com/rustdesk/rustdesk), originally developed by Purslane Tech Pte. Ltd. and the RustDesk community. Copyright in the original code remains with its respective holders. Credit belongs to upstream and FoxxDesk contributors, including translators, testers and maintainers of the libraries and assets bundled by each build.

Legacy Sciter builds use Sciter Engine, copyright Terra Informatica Software, Inc. Windows builds that include the USB Mobile Monitor virtual display driver retain its original Amyuni Technologies Inc. notice. See the [Sciter SDK license](https://github.com/c-smile/sciter-sdk/blob/f33df075d9eb2f8d252cb88f1b2c8096e56197ed/license.htm) and the [driver package](https://github.com/rustdesk-org/rdev/releases/tag/usbmmidd_v2).

## Upstream base

FoxxDesk 1.5.5 incorporates [RustDesk 1.5.5, commit c8fcee54](https://github.com/rustdesk/rustdesk/tree/c8fcee54fa301850cbe22190e0c2dc38ba4f67bf). The upstream gitlink stays at `4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae`. The compatible FoxxDesk branding commit remains `cf7d62dbf7d61913f93cb63d599d844f2991fb2d`.

The 1.5.4 upgrade branch starts from [RustDesk 1.5.4, commit 244a2dc3e](https://github.com/rustdesk/rustdesk/tree/244a2dc3e66453747902824b618f5a73dfd17d80). Its [hbb_common fork](https://github.com/MGuimaraesN/hbb_common/tree/cf7d62dbf7d61913f93cb63d599d844f2991fb2d) adds a branding commit over the pinned upstream revision `4aa4ed2`. The superproject and its submodule retain the recorded upstream history.

FoxxDesk work includes the product branding and platform packaging, configurable Smart CI builds and the Android build recovery tooling. The RustDesk protocol, core remote session features, upstream language translations and support for configuring an ID and relay server come from the upstream code.

## Credits and notices

- [RustDesk contributors](https://github.com/rustdesk/rustdesk/graphs/contributors) and [FoxxDesk contributors](https://github.com/MGuimaraesN/FoxxDesk/graphs/contributors).
- [GNU AGPL v3.0](LICENCE), [Enigo MIT license](libs/enigo/LICENSE) and the notices in vendored source and packaging files.
- The archived localized guides and screenshots in `docs/` retain upstream content and attribution. Consult the two root READMEs for FoxxDesk downloads and project links.
- See [licensing and distribution](docs/LICENSING.md) for bundled components and server obligations.
