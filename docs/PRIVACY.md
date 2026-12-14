# FoxxDesk and connection data

FoxxDesk establishes remote sessions by exchanging connection information with the configured ID server. When the clients need a relay, session traffic is carried through the configured relay. If you use a public server, check its operator and terms. In an unconfigured build from the 1.5.4 upgrade branch, the default rendezvous address comes from the RustDesk-derived `hbb_common` configuration.

A session may share the remote display, input, clipboard, files or audio when the platform and session permissions allow them. Review the sharing settings on the controlled device before granting access. The clients can retain connection history, local settings and logs on the device that runs them.

You can [configure your own server](SELF-HOSTING.md) to choose who operates the ID and relay services. For support, remove passwords, tokens, peer IDs, private addresses and any personal content from logs and screenshots. Use [private vulnerability reporting](../SECURITY.md) for security issues.
