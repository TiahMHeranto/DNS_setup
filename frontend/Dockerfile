FROM node:22-alpine

WORKDIR /app

# Copie des fichiers de dépendances et installation
COPY package*.json .

RUN npm ci

# Copie du reste du projet
COPY . .

# Variable publique disponible au moment du build pour appeler FastAPI via Nginx
ENV NEXT_PUBLIC_API_URL=/api

# Compilation de l'application Next.js
RUN npm run build

ENV NODE_ENV=production \
    PORT=3000

EXPOSE 3000

# Démarrage du serveur Next.js standard
CMD ["npm", "start"]