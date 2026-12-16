# Self-hosted ID and relay servers

A self-hosted deployment runs RustDesk Server OSS separately from the FoxxDesk client. Use the [upstream server installation guide](https://rustdesk.com/docs/en/self-host/rustdesk-server-oss/) or its [Docker documentation](https://rustdesk.com/docs/en/self-host/rustdesk-server-oss/docker/). The ID service is `hbbs` and the relay service is `hbbr`.

1. Deploy a reviewed RustDesk Server OSS version and persist its data, including its key pair. Restrict inbound access to the ports and networks required by your deployment. For native clients, the default listener set is TCP 21115–21117 and UDP 21116. Consult the upstream guide before exposing additional ports.
2. Obtain the server public key, normally in `id_ed25519.pub`, from the server administrator through a trusted channel. Keep the corresponding private key on the server and protect the backup.
3. On both devices, open **Settings → Network → ID/Relay Server** on desktop or **Settings → ID/Relay Server** on mobile. Enter your **ID Server** and the public key in **Key**. Set **Relay Server** if it uses a different address or port. The **API Server** field can stay empty for a standard OSS deployment.
4. Verify both devices show ready, then connect over a trusted test network. To validate relay reachability, test using two different networks where a direct connection cannot be made. Record the client and server versions and the connection type.

If a client stays offline, check DNS, firewalls and server reachability from that device. For a key mismatch, confirm the configured public key with your administrator. See [upstream client configuration](https://rustdesk.com/docs/en/self-host/client-configuration/) and [FoxxDesk support](../SUPPORT.md).

## Português (Brasil)

1. Instale o RustDesk Server OSS no seu servidor seguindo o [guia upstream](https://rustdesk.com/docs/pt/self-host/rustdesk-server-oss/) ou o [guia Docker](https://rustdesk.com/docs/en/self-host/rustdesk-server-oss/docker/). Mantenha os dados de `hbbs` e `hbbr` em armazenamento persistente.
2. Restrinja o acesso de rede às portas necessárias. O conjunto padrão para clientes nativos é TCP 21115–21117 e UDP 21116. Obtenha a chave pública `id_ed25519.pub` diretamente do administrador. Proteja a chave privada e seu backup.
3. Nos dois dispositivos, abra a configuração de **Servidor de ID/Relay**. No desktop, ela fica na seção **Rede**. No celular, fica nas configurações do aplicativo. Informe o endereço de **Servidor de ID** e a **Chave** pública. Preencha **Servidor de relay** se o endereço ou a porta forem diferentes. O **Servidor de API** pode ficar vazio na configuração OSS padrão.
4. Confirme que os dois clientes estão prontos e teste uma sessão autorizada. Teste também a conexão por relay a partir de redes diferentes quando a conexão direta não for possível.

Se a conexão falhar, confira DNS, firewall, endereço e chave nos dois dispositivos. Informe as versões do cliente e do servidor ao pedir [suporte](../SUPPORT.md).
