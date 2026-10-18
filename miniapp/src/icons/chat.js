// 对话工具图标与 AppIcon 共用描边、遮罩及颜色机制。
const paths = {
  "chat-history": '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9 4v16M13 9h4M13 13h4"/>',
  "chat-new": '<path d="M7 4h10a4 4 0 0 1 4 4v7a4 4 0 0 1-4 4H9l-6 3V8a4 4 0 0 1 4-4Z"/><path d="M12 8v7M8.5 11.5h7"/>',
};

const icons = Object.fromEntries(Object.entries(paths).map(([name, path]) => [
  name,
  `data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#34473f" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${path}</svg>`)}`,
]));

export function chatIconDataUri(name) {
  return icons[name] || "";
}
