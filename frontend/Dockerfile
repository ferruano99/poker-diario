FROM node:20-slim

WORKDIR /app

# Capa de dependencias cacheable.
COPY package.json ./
RUN npm install

COPY . .

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
