# Deploy on Oracle Cloud Always Free (Ampere A1)

This is the target deployment for the demo: an always-on ARM VM with Docker
Compose and Caddy for automatic HTTPS. The container embeds the index and the
embedding/rerank model caches, so a cold start needs no network.

Measured footprint of the image: **~1.04 GiB** working set at idle, ~21 s startup
on a slow emulated VM (native ARM is faster). The Always Free `VM.Standard.A1.Flex`
shape is plenty.

> Always Free limits (checked 2026-12-09): 2 OCPU and 12 GB RAM total, 200 GB
> block storage, 10 TB outbound/month. Allocate **2 OCPU / 4 GB** to one
> instance. Memory use (~1.4 GB with the OS) stays above Oracle's 20% idle
> threshold, which reduces the chance of idle reclamation.

## 1. Create the instance

1. Sign up at <https://signup.cloud.oracle.com/> (credit/debit card is required
   for identity verification; Always Free resources are not charged).
2. Create a VCN with the default wizard, then a compute instance:
   - **Image:** Ubuntu 24.04 (Always Free eligible)
   - **Shape:** `VM.Standard.A1.Flex`, **2 OCPU / 4 GB**
   - **Boot volume:** 50 GB
   - **Public IPv4:** assign one, then reserve it so the address is stable
   - Add your SSH public key
3. If you get `Out of host capacity`, retry in another availability domain or
   later; this is common for free A1 shapes.

## 2. Open ports

In the VCN **Security List**, allow ingress:

- TCP 22 from your own IP
- TCP 80 from `0.0.0.0/0`
- TCP 443 from `0.0.0.0/0`
- UDP 443 from `0.0.0.0/0` (HTTP/3; optional)

Keep all other ingress closed.

## 3. Prepare the VM

```bash
ssh ubuntu@<PUBLIC_IP>

sudo apt-get update
sudo apt-get install -y ca-certificates curl git
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"
newgrp docker
sudo systemctl enable --now docker

# Optional but recommended for the first image build on 4 GB.
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapoff -a && sudo swapon -a
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

If ports 80/443 are still unreachable, check the image firewall and persist the
rules:

```bash
sudo iptables -L INPUT -n --line-numbers
sudo ufw status
# Example if using ufw:
sudo ufw allow 80/tcp && sudo ufw allow 443/tcp && sudo ufw allow 443/udp
```

## 4. Deploy

```bash
sudo mkdir -p /opt/wcag-assistant
sudo chown "$USER":"$USER" /opt/wcag-assistant
git clone https://github.com/b11dg/wcag-assistant.git /opt/wcag-assistant
cd /opt/wcag-assistant

cp .env.example .env
chmod 600 .env
$EDITOR .env
```

Fill in at least:

```env
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_API_KEY=...
LLM_MODEL=...
MAX_OUTPUT_TOKENS=4000
DOMAIN=<your-hostname>
```

`DOMAIN` is for Compose/Caddy and is ignored by the app. If you do not have a
domain, use a free `sslip.io` hostname that resolves to the reserved IP, e.g.
`DOMAIN=130-61-1-2.sslip.io`. With your own domain, create a **DNS-only** `A`
record pointing at the reserved public IP.

Build on the VM (native ARM64; first build downloads dependencies and models and
builds the index, expect several minutes):

```bash
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml ps
```

Caddy obtains a Let's Encrypt certificate for `DOMAIN` automatically.

## 5. Start on boot

```bash
sudo cp deploy/wcag-assistant.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now wcag-assistant
```

Docker also has `restart: unless-stopped`, so containers survive crashes and
daemon restarts.

## 6. Smoke test

```bash
curl -fsS https://<DOMAIN>/api/health
# expect "index_loaded":true

curl -N -X POST https://<DOMAIN>/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"question":"Каков минимальный размер цели нажатия?"}'

curl -N -X POST https://<DOMAIN>/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"question":"Яка мінімальна цільова область дотику?"}'
```

Also verify one refusal (an off-topic question in any language) and that the SPA
loads at `https://<DOMAIN>/`.

## 7. Updates

```bash
cd /opt/wcag-assistant
git pull
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d
```

## Notes and caveats

- Always Free has **no SLA**. Keep the instance busy enough to avoid the idle
  reclamation policy (memory above 20%, as above) and use Oracle Monitoring.
- The A1 shape is ARM64. All dependencies resolve for
  `aarch64-unknown-linux-gnu`; build the image on the VM or with a multi-arch
  builder.
- Secrets live only in `/opt/wcag-assistant/.env` (gitignored, mode 600). The
  image never contains them.
- Caddy certificates persist in the `caddy_data` volume across restarts.
- If you later put Cloudflare in front, either keep the record **DNS-only** or
  switch Caddy to a DNS challenge; the default HTTP challenge is simplest.
