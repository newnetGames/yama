/**
 * localStorage 命名空间封装。
 *
 * 生产环境三个子系统（life / ghost / admin）部署在同一 origin（如 localhost:8080），
 * 仅靠路径前缀（/life/、/ghost/、/admin/）区分；而 localStorage 是按 origin 隔离的，
 * 不是按路径，因此若都用相同的 key（如 access_token）就会互相污染登录态。
 *
 * 这里用各子系统的 Vite BASE_URL 作为命名空间前缀，做到：
 *  - prod：同 origin 但 BASE_URL 不同（life/ghost/admin）→ key 自动区分
 *  - dev ：各 app 跑在不同端口（origin 不同）→ localStorage 天然隔离，无影响
 */
function getAppNamespace(): string {
  const base =
    (typeof import.meta !== 'undefined' && import.meta.env?.BASE_URL) || '/';
  const ns = base.replace(/^\/+|\/+$/g, ''); // 去掉首尾斜杠
  return ns || 'root';
}

/** 给业务 key 加上当前子系统的命名空间前缀。 */
export function namespacedKey(key: string): string {
  return `yama_${key}_${getAppNamespace()}`;
}

export default namespacedKey;
