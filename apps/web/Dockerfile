FROM node:22-bookworm-slim
WORKDIR /web
COPY apps/web/package*.json ./
RUN npm ci
COPY apps/web .
ENV API_ORIGIN=http://api:8000
ARG NEXT_PUBLIC_CONTACT_EMAIL
ENV NEXT_PUBLIC_CONTACT_EMAIL=$NEXT_PUBLIC_CONTACT_EMAIL
ARG SITE_URL
ENV SITE_URL=$SITE_URL
RUN npm run build
CMD ["npm","start"]
