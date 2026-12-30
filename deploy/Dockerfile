FROM caddy:2-alpine
COPY deploy/site.Caddyfile /etc/caddy/Caddyfile
COPY paint.html recolor.js style.css /srv/
# The 3D viewer is not published, so its menu goes too. Fails if the line is not found.
RUN grep -q '<nav>.*</nav>' /srv/paint.html && sed -i '/<nav>.*<\/nav>/d' /srv/paint.html
