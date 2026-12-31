FROM caddy:2-alpine
COPY deploy/site.Caddyfile /etc/caddy/Caddyfile
COPY paint.html index.html style.css recolor.js logo.svg logo.png *.webp *.mjs *.glb /srv/
# The Wing Zero model is not published, so its menu entry goes too. Fails if the line is not found.
RUN grep -q '^ *wing: {.*wing_zero' /srv/index.html && sed -i '/^ *wing: {.*wing_zero/d' /srv/index.html
# A third less to download.
RUN gzip -k9 /srv/*.glb
