# Stage 1: Base
FROM node:18-alpine as base
WORKDIR /app
COPY package.json .
RUN npm install
COPY . .

# Stage 2: Dev
FROM base as dev
# Expose Vite Port
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host"]

# Stage 3: Build
FROM base as build
RUN npm run build

# Stage 4: Serve
FROM nginx:alpine as prod
COPY --from=build /app/dist /usr/share/nginx/html
# Optional: Copy custom nginx config if we need to proxy /api to backend
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
