# Deploying Autocity with Docker Compose

Autocity (`/`, [tools/autocity/README.md](../tools/autocity/README.md)) runs on one Docker machine, such as a Mac Studio with Docker Desktop (#i174). The image is built on a laptop with the twin built and shipped over, together with the data, by `deploy/ship.sh`; the target needs Docker and nothing else, no checkout.

| Container | What |
|---|---|
| `autocity` | The twin (Vite, port 5273, not published) and the Autocity API (127.0.0.1:5274, reached only through the twin's `/api` proxy). Agent runs start `claude -p` here, signed in with a **Claude Code subscription token** from `claude setup-token`, not an API key |
| `caddy` | The only open ports (80, 443): a team password in front of everything, HTTPS when the address is a real domain |

## The folder on the target

`compose.yaml` (repository root) mounts plain folders next to itself, so everything that persists can be read and written from the host:

| Folder | In the container | What |
|---|---|---|
| `data/` | `/app/data` | Receipts, toolkit exports, registered cities, plans. Shipped: git's tracked files, about 1 GB |
| `twin/public/data/` | `/app/twin/public/data` | What the viewer reads, including Seattle's fine-tuned 3D model. Shipped: the built twin, about 4 GB |
| `runs/` | `/app/runs` | Job status, agent transcripts, trials |
| `claude-state/` | `/home/node/.claude` | Claude Code state and the PangeAI toolkit sign-in |
| `compose.yaml`, `deploy/Caddyfile` | | Shipped with the data |
| `autocity-image.tar.gz` | | The image, about 1.5 GB; loaded once with `docker load` |
| `.env` | | Your secrets; written on the target, never shipped |

- Local Autocity runs and Seattle's two source models stay on the laptop; the viewer streams `seattle-*-browser.glb`
- Runs on the target write into these folders and survive restarts and updates. Shipping again sends only changed data and keeps what runs added
- The twin runs Vite's development server, not a static build: a finished run writes files the viewer must see without a rebuild
- Without the data the `autocity` container stops with "The data folders are empty"
- The image is built for the laptop's CPU: an Apple-silicon laptop for an Apple-silicon Mac Studio

## Step by step

**On the laptop**, in the checkout:

1. `make twin-data` on current `main` (about 10 minutes): Seattle's model and the city data, matching the code.
2. `claude setup-token`: prints a long-lived token for your Claude subscription. Keep it for step 5.
3. Ship. The Mac Studio needs **Remote Login** on (System Settings → General → Sharing); the first run sends about 6.5 GB:
   ```bash
   deploy/ship.sh <you>@<studio>.local          # into ~/autocity on the Mac Studio
   ```
   Without Remote Login: `deploy/ship.sh /Volumes/<disk>/autocity`, then carry the folder over.

**On the Mac Studio:**

4. Docker Desktop: Settings → General → "Start Docker Desktop when you sign in"; Resources → at least 8 GB memory. System Settings → Energy: keep the Mac from sleeping, or nobody reaches it.
5. In `~/autocity`: load the image, make a password hash, write `.env` ([SEC-1]: never commit or share it):
   ```bash
   cd ~/autocity
   docker load -i autocity-image.tar.gz
   docker run --rm caddy:2 caddy hash-password --plaintext '<team password>'
   ```
   `.env`, single quotes keep the `$` signs of the hash:
   ```
   CLAUDE_CODE_OAUTH_TOKEN='<token from step 2>'
   AUTOCITY_DOMAIN='http://<studio>.local'
   AUTOCITY_USER='team'
   AUTOCITY_PASSWORD_HASH='<output of caddy hash-password>'
   ```
   `AUTOCITY_DOMAIN` is the address people type:
   - `http://<studio>.local` (the name in System Settings → General → Sharing): plain HTTP inside your home network. The password crosses the network unencrypted; fine at home, not on public Wi-Fi
   - `autocity.example.org`: a real domain whose DNS points at your home's public address, with the router forwarding ports 80 and 443 to the Mac Studio. Caddy then gets a Let's Encrypt certificate by itself
   - left out: `https://localhost`, only on the Mac Studio itself
6. Start:
   ```bash
   docker compose up -d
   docker compose logs -f autocity     # wait for "autocity API on ..." and Vite's "ready", then Ctrl-C
   ```
7. Sign in to the PangeAI toolkit, once. The container has no browser, and its sign-in link cannot be clicked or copied out of the terminal, so Claude Code hands the link to a script that writes it into the shared `claude-state/` folder (worked on the Mac Studio, 6 December). Terminal 1:
   ```bash
   printf '#!/bin/sh\necho "$1" > /home/node/.claude/login-url.txt\n' > claude-state/browser.sh
   chmod +x claude-state/browser.sh
   docker compose exec -e BROWSER=/home/node/.claude/browser.sh autocity claude    # /mcp → pangeai → Authenticate
   ```
   Terminal 2: `open "$(cat claude-state/login-url.txt)"` and approve in the browser. It then lands on `http://localhost:<port>/callback?...` and fails to load, because that port is inside the container: copy the address from the address bar and run `docker compose exec autocity curl -s '<the address>'`. `/mcp` in terminal 1 now shows pangeai connected; `/exit`. The sign-in lands in `claude-state/`, agent runs use it, and it survives restarts.
8. Check: open the address from step 5, enter `team` and the password: Autocity. `<address>/?result=seattle` shows Seattle's 3D model with its improvements. A search for a city starts the locate agent; its Details log shows `pangeai.find_place`.

## Public address through Cloudflare Tunnel

Instead of an address in the home network: Cloudflare gives a public HTTPS address and forwards it through an outgoing tunnel, so the Mac Studio needs no open ports and no router setup. Caddy's team password stays in front.

1. Cloudflare dashboard → **Zero Trust → Networks → Tunnels → Create a tunnel** → type **Cloudflared**, a name such as `autocity`. Copy the token from the install command it shows (the long string after `--token`); you do not install anything from that page
2. In the tunnel → **Public Hostname → Add**: a subdomain on a domain in your Cloudflare account (e.g. `autocity.example.org`), service type **HTTP**, URL `caddy:80`
3. In `.env` on the Mac Studio, set or add:
   ```
   AUTOCITY_DOMAIN=':80'
   CLOUDFLARE_TUNNEL_TOKEN='<token from step 1>'
   ```
   `:80` makes Caddy answer plain HTTP for any name: Cloudflare does the HTTPS
4. `docker compose --profile tunnel up -d`. Use `--profile tunnel` for every later `up` too, or the tunnel container stays off
5. Open `https://autocity.example.org`: the team password, then Autocity

Not tried yet ([EVID-1]): Seattle's 2080 model is 588 MB in one file; hypothesis: Cloudflare streams it without caching (its 512 MB cache limit then does not matter), but a slow first load is likely.

## Day to day

| Task | How |
|---|---|
| New code or twin data | Laptop: `git pull`, `make twin-data` if the data changed, `deploy/ship.sh <you>@<studio>.local`. Mac Studio, in `~/autocity`: `docker load -i autocity-image.tar.gz && docker compose up -d` |
| Open it on the Mac Studio itself | `http://localhost:5273`, no password: that port is published to the Mac alone, not to the network or the tunnel |
| Logs | `docker compose logs -f autocity` |
| Stop / start | `docker compose down` / `docker compose up -d`. The folders stay |
| Back up | Copy `~/autocity` without `autocity-image.tar.gz`; `.env` holds secrets |

`docker compose` reads `.env` for every command, `logs` included; run it in `~/autocity`. In a checkout the same `compose.yaml` works with `docker compose up -d --build`, using the checkout's own `data/`, `twin/public/data/` and `runs/`.

## Limits and open questions

- **Subscription terms.** A subscription is meant for one person's own use. Letting a team or the public start runs on it may need an API key; check Anthropic's terms before sharing the address beyond the team (hypothesis, not checked)
- **Cost caps.** `--max-budget-usd` per agent stage still applies; on a subscription it counts API-equivalent dollars and stops a stage at the cap, while the subscription's usage limits apply too
- **One run at a time.** The API refuses a second city run while one is running
- **Tested on 6 December** on a MacBook (Apple silicon, Docker Desktop), playing the Mac Studio: `deploy/ship.sh` into a local folder (image file 1.5 GB, 3,041 data files, browser models only); there, with the local image deleted, `docker load` and `docker compose up -d` started without a build; without password 401, with the throwaway one 200; Seattle's 2080 model (588 MB) and `/api/cities/seattle/result` 200; the container's user writes into all four folders and the files appear on the host. **Not tested:** shipping over SSH to a second machine, and an agent run with a real token
