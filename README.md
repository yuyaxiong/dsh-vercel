# dsh-vercel

Connects DeepSeek Harness to the official [Vercel MCP server](https://vercel.com/docs/agent-resources/vercel-mcp)
at `https://mcp.vercel.com`.

The bundle mounts [`@deepseek-ai/dsh-mcp-client`](https://www.npmjs.com/package/@deepseek-ai/dsh-mcp-client)
and points it at the shared endpoint with a bearer token. Your model then sees the Vercel tools as
`mcp__vercel__*`: projects, deployments, runtime logs, runtime errors, Web Analytics, domains, the
board, AI Gateway, and the Vercel documentation search.

把 DeepSeek Harness 接到 Vercel 官方 MCP 服务器 `https://mcp.vercel.com`。模型获得 `mcp__vercel__*` 工具。

## Install

### From the plugin market

1. In the DSH sidebar open **Plugins**, switch on **Custom plugin indexes** under **Experimental plugins**.
2. Add this index source:
   `https://yuyaxiong.github.io/dsh-vercel/index.json`
3. Open the **Discover** tab, pick **Vercel**, and install it.

### From the command line

```sh
dsh plugin --profile <profile> add github:yuyaxiong/dsh-vercel
```

Then restart the host so the bundle mounts:

```sh
systemctl restart dsh-web
```

## Prerequisites on your machine

The bundle carries no credentials. Two things must exist on the host.

**1. A Vercel access token in the environment.** The loader reads `VERCEL_TOKEN` at mount time.

```sh
export VERCEL_TOKEN=your_token_here
```

For a systemd-managed host, point the unit at an environment file:

```ini
# /etc/systemd/system/dsh-web.service
EnvironmentFile=-/etc/vercel-mcp.env
```

```sh
printf 'VERCEL_TOKEN=%s\n' "$VERCEL_TOKEN" > /etc/vercel-mcp.env
chmod 600 /etc/vercel-mcp.env
systemctl daemon-reload
```

**2. The Vercel CLI, logged in to the same account.** The CLI and the MCP server use separate
authentication, so the token in step 1 does not log the CLI in.

```sh
npm install --global vercel@latest
vercel login --token "$VERCEL_TOKEN"
```

Create a token at <https://vercel.com/account/tokens>.

## Verify

```sh
dsh headless "Call the tool mcp__vercel__list_teams and reply with the team name."
```

A healthy setup answers with your team name. An empty answer means the token is missing or wrong;
check that the host process really exports `VERCEL_TOKEN`.

## Troubleshooting

**`api.vercel.com` times out.** Some networks cannot reach Vercel's legacy anycast address, so the
MCP handshake and the OAuth token exchange both stall. Point the host at an address that answers:

```sh
getent hosts api.vercel.com
echo '64.239.109.65 api.vercel.com' | sudo tee -a /etc/hosts
```

Check the address still answers before you pin it, and update the line when Vercel moves the range.

**The tools mount but every call fails.** The host process did not export `VERCEL_TOKEN`, so the
header went out as `Bearer undefined`. Export it, then restart the host.

**`vercel login` never completes.** Device codes expire after ten minutes, and Vercel only lets its
own clients use the device grant. Use `vercel login --token "$VERCEL_TOKEN"` instead.

## Scope

This bundle owns the DSH-side wiring only: the `@deepseek-ai/dsh-mcp-client` dependency and the
`mcp-vercel` entry. The CLI, the skills, the token and the DNS facts stay on the machine, because a
package cannot install a global binary and must never carry a secret.

## License

MIT
