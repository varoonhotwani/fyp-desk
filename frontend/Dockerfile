# Stage 1: build the React app
FROM node:24-alpine AS build
WORKDIR /srv
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: only Nginx and the built files
FROM nginx:1.28-alpine
ENV PORT=80 NGINX_ENTRYPOINT_LOCAL_RESOLVERS=1
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /srv/dist /usr/share/nginx/html
