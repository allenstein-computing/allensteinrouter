# Deploy: router.allensteincomputing.eu

AllensteinRouter binds to loopback only. Expose it through a reverse proxy
(Caddy or nginx) with HTTPS on a server you control. An inbound API key is
mandatory for any public deployment.

## 1. Server install (Linux, Python 3.10+)

```bash
git clone https://github.com/allenstein-computing/allensteinrouter.git
cd allensteinrouter
sudo useradd --system --no-create-home allensteinrouter || true
# environment file (never commit it):
cat > /etc/allensteinrouter.env  # chmod 600, owner root
OPENROUTER_API_KEY=__PUT_KEY_HERE__
NASZ_ROUTER_KEY=__GENERATE_RANDOM_32_PLUS_CHARS__
ALLENSTEIN_ORCA_API_KEY=__PUT_ORCA_KEY_HERE__
ALLENSTEIN_NO_R9=1
```

## 2. systemd unit

```ini
[Unit]
Description=AllensteinRouter
After=network-online.target
Wants=network-online.target

[Service]
User=allensteinrouter
EnvironmentFile=/etc/allensteinrouter.env
ExecStart=/usr/bin/python3 /opt/allensteinrouter/router.py
Restart=on-failure
NoNewPrivileges=true
ProtectSystem=strict
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

Adjust the path to where you cloned the repo, then:

```bash
sudo cp allensteinrouter.service /etc/systemd/system/  # if you save the unit as a file
sudo systemctl daemon-reload
sudo systemctl enable --now allensteinrouter
curl -s http://127.0.0.1:4010/health
```

## 3. Reverse proxy

Caddy (automatic HTTPS):

```caddyfile
router.allensteincomputing.eu {
    reverse_proxy 127.0.0.1:4010
}
```

nginx alternative (terminate TLS yourself, e.g. with certbot):

```nginx
server {
    listen 443 ssl;
    server_name router.allensteincomputing.eu;
    ssl_certificate     /etc/letsencrypt/live/router.allensteincomputing.eu/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/router.allensteincomputing.eu/privkey.pem;
    location / {
        proxy_pass http://127.0.0.1:4010;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_buffering off;  # required for SSE streaming
    }
}
```

## 4. DNS

In the DNS panel for allensteincomputing.eu add:

```
router  A  YOUR_SERVER_PUBLIC_IP
```

Wait for propagation, then verify over HTTPS with the inbound key:

```bash
curl -s https://router.allensteincomputing.eu/v1/models -H "Authorization: Bearer YOUR_NASZ_ROUTER_KEY" | head -c 300
curl -s https://router.allensteincomputing.eu/v1/chat/completions \
  -H "Authorization: Bearer YOUR_NASZ_ROUTER_KEY" -H "Content-Type: application/json" \
  -d '{"model":"kilo/kilo-auto/free","messages":[{"role":"user","content":"Reply with exactly: ok"}],"max_tokens":64}'
```

## Notes

- The `r9/` upstream (local 9Router) is disabled on the server via
  `ALLENSTEIN_NO_R9=1`; keep it only for local installs.
- The `uno/` list is dynamic (UnoRouter free tier) and may contain
  non-chat endpoints; filter client-side if needed.
- Never expose port 4010 directly; always go through the proxy + key.
- Rotate `NASZ_ROUTER_KEY` if it ever leaks; clients just update their
  provider `apiKey`.