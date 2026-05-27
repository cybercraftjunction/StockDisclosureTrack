FROM node:20-alpine

WORKDIR /app

# Backend URL for Next.js rewrites at build time (Docker network hostname)
ARG API_URL=http://backend:8000/api/v1
ENV API_URL=${API_URL}
ENV NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1

COPY package.json package-lock.json* ./
RUN npm install

COPY . .

RUN npm run build

EXPOSE 3000

CMD ["npm", "start"]
