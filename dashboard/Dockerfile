FROM node:20-alpine

WORKDIR /app

ENV NODE_ENV=development

COPY package.json ./
RUN npm install

COPY . .

EXPOSE 3000

# dev server picks up source/data changes — fine for demo
# for prod replace with: RUN npm run build  +  static server
CMD ["npm", "run", "dev"]
