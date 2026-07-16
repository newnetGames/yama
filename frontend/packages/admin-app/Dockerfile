# 管理端前端镜像：builder 构建，runtime 用 nginx 托管静态资源
FROM node:20-alpine AS builder
WORKDIR /app

RUN npm install -g pnpm@9

# 构建阶段必须安装 devDependencies（vite/typescript），防止被 NODE_ENV=production 跳过
ENV NODE_ENV=development

# 复制整个 monorepo（pnpm workspace 需要 shared 包）
COPY . .

# 安装依赖并构建目标 app（APP_BASE 设定部署路径前缀 /admin/）
RUN pnpm install --frozen-lockfile || pnpm install
RUN APP_BASE=/admin/ pnpm --filter @yama/admin-app build

FROM nginx:alpine AS runtime
COPY --from=builder /app/packages/admin-app/dist /usr/share/nginx/html
COPY nginx/frontend-default.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
