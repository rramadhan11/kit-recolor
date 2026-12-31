# Deploying kit-recolor

Both pages go online: the photo tool at `/` and the 3D page at `/index.html`, with the rhino and owl models. The Wing Zero model is a Bandai/Sunrise design, so it stays off the site and the `Dockerfile` takes it out of the menu. The rhino and owl files are not in the repository (see `.gitignore`), so deploying only works from the owner's machine. It runs in one small container (`kit-recolor:local`) on a VPS that already has a Caddy container terminating TLS for other sites. The container joins that Caddy's Docker network as `kit-recolor:80` and publishes no host port. Photos and paint stay in each visitor's browser, so there is no data to back up here.

| What | Where |
| --- | --- |
| VPS | `sumoagent` in the SSH config |
| Code on the VPS | `~/projects/kit-recolor` |
| Shared Caddyfile | `~/medic-quickcomm/Caddyfile` |

## Updating

Run `deploy/deploy.sh` from your machine.

## First time only

1. Add a DNS A record for `kit-recolor.gemps.my.id` that points to the VPS. Do this first: Caddy asks for the certificate as soon as it is reloaded.
2. Run `deploy/deploy.sh`. It ends with "does not answer yet", because Caddy does not know the site.
3. Append `Caddyfile.snippet` to the shared Caddyfile and reload. That file is bind-mounted as a single file, so append in place with `cat >>`. An editor that replaces the file leaves the container reading the old one.

```sh
cd ~/medic-quickcomm
cp Caddyfile Caddyfile.bak-$(date +%F-%H%M)
cat ~/projects/kit-recolor/deploy/Caddyfile.snippet >> Caddyfile
docker exec medic-quickcomm-caddy-1 caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
docker exec medic-quickcomm-caddy-1 caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
```

If the site has no certificate after a minute, look for `kit-recolor` in `docker logs medic-quickcomm-caddy-1`. Caddy can give up after a passing Let's Encrypt error; the same `caddy reload` with `--force` makes it try again.
