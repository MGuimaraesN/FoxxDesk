# hbb_common for FoxxDesk

MGN Systems maintains this fork for [FoxxDesk 1.5.5](https://github.com/MGuimaraesN/FoxxDesk/tree/upgrade/foxxdesk-1.5.5). The crate supplies shared configuration, network transport and protocol types. [FoxxDesk website](https://desk.foxxs.site)

The branch uses the RustDesk 1.5.5 submodule revision as its base. Copyright and attribution remain with the upstream contributors. [Source revision](https://github.com/rustdesk/hbb_common/tree/4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae)

The stable help key `rustdesk docs home` opens the FoxxDesk setup guide. The X11 help key points to the upstream Linux documentation. The crate name, wire identifiers and macOS configuration namespace support compatibility with existing clients and installations. The project homepage and help links are independent of the ID and relay settings.

Run `cargo test --locked -p hbb_common` from the FoxxDesk workspace. Use the submodule commit recorded by the parent checkout to reproduce its build.
