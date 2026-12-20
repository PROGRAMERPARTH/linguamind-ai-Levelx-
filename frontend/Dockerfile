FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
ARG VITE_API_URL=/api/v1
ENV VITE_API_URL=${VITE_API_URL}
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY nginx/start.sh /usr/local/bin/start-nginx
RUN chmod +x /usr/local/bin/start-nginx
ENTRYPOINT ["/usr/local/bin/start-nginx"]
CMD ["nginx", "-g", "daemon off;"]
ENV PORT=80 BACKEND_HOST=backend:8000
EXPOSE 80
