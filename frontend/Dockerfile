# Docker image for the FRONTEND (the React app: public site + client module + admin module).
#   docker build -t <dockerhub-user>/insurance-frontend:1.0 frontend
# Two stages ("multi-stage build"): Node is only needed to BUILD the app, so the final image
# contains just nginx + the built files (much smaller).

# ---- Stage 1: build the React app into static HTML/JS/CSS files (the dist/ folder) ----
FROM node:24-alpine AS build
WORKDIR /app
# Install packages first (cached by Docker until package.json / package-lock.json change)
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# The browser calls "/api/...". Same address as the page itself -> nginx below forwards it to the gateway
ARG VITE_API_URL=/api
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

# ---- Stage 2: serve the built files with nginx ----
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
