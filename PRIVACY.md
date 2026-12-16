# FoxxDesk privacy policy

[Português (Brasil)](PRIVACY.pt-BR.md) · [Website edition](https://desk.foxxs.site/privacy/)

Revision drafted on 14 December 2026 for FoxxDesk 1.5.5. MGN Systems will record the effective date when it publishes the policy.

## Connection data

The ID server can see your source IP and receive a device ID, device UUID or machine identifier, public key and protocol state. Session negotiation can exchange peer IDs, IP addresses, ports and network capabilities. The FoxxDesk submodule defaults to `foxxdesk.mguimaraesn.dev` for ID and relay. RustDesk's `rs-ny.rustdesk.com` is a fallback when the client lacks a higher-priority ID server. FoxxDesk can contact infrastructure on startup, before a remote session begins.

Direct sessions exchange traffic with the peer. A relayed session travels through the configured or negotiated relay. Depending on the platform and permissions, a session can carry the screen, input, audio, clipboard, files, chat, printing or terminal activity. A connected peer can retain received data. Review the permissions and ask the organization providing the session about its practices.

## Configuration, accounts and local records

Operators can choose compatible ID and relay services and their public key with the [self-hosting guide](docs/SELF-HOSTING.md). The Windows MSI can defer startup. That option postpones the first launch. The configured connection settings apply when FoxxDesk starts later.

Managed APIs can receive device and account data, OS and app versions, hostname, username, CPU, memory and audit events, such as peer IDs and file names or paths. Managed deployments with recording upload enabled can send recordings to their configured API. Account features may use a configured identity provider or the RustDesk public account API. Authentication credentials and tokens go to the service used for sign-in.

The device can retain settings, history, IDs, keys, saved-credential or account state, logs and local recordings. Local retention depends on rotation, deletion and backups. Uninstalling can leave user data. Remove sensitive data before sharing logs. Operators determine access and retention on their servers. Retention and operator responsibilities for the default FoxxDesk endpoint have yet to be confirmed.

## Updates, website and other providers

The software updater in this revision makes no automatic version request. Opening downloads, Help or documentation sends a web request to the selected host. The static website contains no analytics scripts or cookie-setting code. Hosting and DNS providers can process connection metadata under their own policies.

The reviewed client source has no active Firebase Analytics or Crashlytics configuration. Final packages and first-run traffic still need verification. The optional Amyuni virtual display component in some Windows packages carries a notice about possible advertising pages. The behavior and destinations require validation in FoxxDesk. [Amyuni component notice](https://github.com/rustdesk-org/rdev/releases/tag/usbmmidd_v2)

Read the policy for each service you use. [RustDesk](https://rustdesk.com/privacy/) · [GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement) · [Cloudflare](https://www.cloudflare.com/privacypolicy/)

## Rights and contact

MGN Systems maintains the software. For server data, contact the service operator. For an organization-managed session, contact the organization responsible. Applicable rights may include access, correction, deletion, restriction, objection or portability. The responsible operator should confirm its role, lawful basis, international transfers, retention and private contact. [LGPD](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm) · [GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/)

Project questions can go to [support](SUPPORT.md). Use [private reporting](SECURITY.md) for vulnerabilities. A dedicated private contact for FoxxDesk privacy requests is pending. Keep personal data out of public project channels.

## Revision history

- 14 December 2026. Policy for the 1.5.5 validation sources, including the `hbb_common` connection and help settings. See the [technical inventory](docs/signpath/PRIVACY_AUDIT.md).
