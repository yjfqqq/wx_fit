// 运动类别专属矢量图标：与 Tabler / AppIcon 共用 24x24 网格、1.8 线宽、圆头描边及 mask 着色机制。
// 覆盖全部 53 种系统运动（与 icons/index.js 中已有 walk/run/bike/swimming/barbell 互补，零撞车）。
const paths = {
  // —— 步行 ——
  "ex-brisk-walk":
    '<circle cx="14" cy="4.5" r="1.6"/><path d="M9 19l2-5.5 2.5-2.5 1.5 3 2.5 1M11.5 13.5l3 2.5.5 3.5M10 10.5l1.5-2 2.5 1"/><path d="M4 9h3.5M3 13h3"/>',
  "ex-stairs":
    '<path d="M4 19h4v-4h4v-4h4V7h4"/><path d="M5 10l5-5m0 0H6.5M10 5v3.5"/>',
  "ex-mountain":
    '<path d="M3 19l6.5-11 4.5 7 2.5-3.5L21 19H3z"/><path d="M7.5 11.5l2 1.5 2-1.5"/>',

  // —— 跑步 ——
  "ex-run-mid":
    '<circle cx="15" cy="4.5" r="1.6"/><path d="M7 18l3-4 2.5 1 2 4M10.5 10l2.5-2 2.5 2 2.5-.5M13 8l-1.5 5"/><path d="M3 9h4M4 13h3"/>',
  "ex-sprint":
    '<circle cx="16.5" cy="4.5" r="1.6"/><path d="M8.5 18.5l3-4 3 .5 1.5 4M11 9.5l3-2 2.5 2 3-1M14 7.5l-2 5.5"/><path d="M3 7.5h4.5M2.5 11h4M3.5 14.5h3"/>',
  "ex-race-walk":
    '<path d="M4 16.5h15a2 2 0 0 0 1-3.7l-3.2-1.6-2-3.2H11l-1.2 2.2A3 3 0 0 1 7.2 12H5.5A1.5 1.5 0 0 0 4 13.5v3z"/><path d="M4 19.5h16M13.5 10.5l1.5 1M11.5 11.5l1.5 1"/>',

  // —— 骑行 ——
  "ex-road-bike":
    '<circle cx="6.5" cy="16.5" r="3.2"/><circle cx="17.5" cy="16.5" r="3.2"/><path d="M6.5 16.5l4-6.5h4.5l2.5 6.5M11.5 16.5l-1-6.5M14.5 10l1.5-2.5h2M9.5 10h2.5"/><path d="M3 7h4M2.5 10h3"/>',
  "ex-spin-bike":
    '<circle cx="17" cy="14.5" r="3.2"/><path d="M4 19.5h16M7 19.5l3-7.5h5.5M10 12L8.5 8.5H6.5M15.5 12l1.5-5h2.5M11 16h2.5"/>',

  // —— 游泳 ——
  "ex-breaststroke":
    '<circle cx="12" cy="7.5" r="2"/><path d="M6 12.5c1.5-2 3.5-2.5 6-2.5s4.5.5 6 2.5"/><path d="M3 16c1.5 1 3 1 4.5 0s3-1 4.5 0 3 1 4.5 0 3-1 4.5 0M3 19.5c1.5 1 3 1 4.5 0s3-1 4.5 0 3 1 4.5 0 3-1 4.5 0"/>',
  "ex-backstroke":
    '<circle cx="7" cy="10.5" r="1.8"/><path d="M10 12l5.5-.5L19 9.5M12.5 11.5l2-5"/><path d="M3 16c1.5 1 3 1 4.5 0s3-1 4.5 0 3 1 4.5 0 3-1 4.5 0M3 19.5c1.5 1 3 1 4.5 0s3-1 4.5 0 3 1 4.5 0 3-1 4.5 0"/>',

  // —— 器械 ——
  "ex-jump-rope":
    '<path d="M6 5v4M18 5v4"/><rect x="4.8" y="4" width="2.4" height="5" rx="1"/><rect x="16.8" y="4" width="2.4" height="5" rx="1"/><path d="M6 9c0 8.5 2.7 11 6 11s6-2.5 6-11"/>',
  "ex-elliptical":
    '<path d="M4 19.5h16M16.5 19.5V7l2-2M12.5 19.5l1.5-10 2-1"/><ellipse cx="10" cy="15.5" rx="4.5" ry="2.2"/><path d="M7.5 15.5h5"/>',
  "ex-rowing":
    '<circle cx="9.5" cy="6.5" r="1.7"/><path d="M4 19h16M8.5 15.5h3.5M10 9.5l-1 4 4.5 1.5 1.5 2.5M10 10.5l4.5 1 4-2.5"/><path d="M18.5 8.5v10.5"/>',
  "ex-treadmill":
    '<path d="M4 18.5l14.5-2.5a1.5 1.5 0 0 1 1.5 1.5v1.5H4v-.5z"/><path d="M17.5 16l2-10.5-3.5-1.5M13 11.5l5.5-2"/>',

  // —— 柔韧 ——
  "ex-yoga":
    '<circle cx="12" cy="5.5" r="1.8"/><path d="M12 9v4.5M7 11.5c1.5-1 3.2-1.5 5-1.5s3.5.5 5 1.5M6.5 17.5c1.8-1.5 3.6-2 5.5-2s3.7.5 5.5 2M7 18.5h10"/>',
  "ex-pilates":
    '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4.5"/><path d="M12 4v3.5M12 16.5V20M4 12h3.5M16.5 12H20"/>',
  "ex-stretch":
    '<circle cx="10.5" cy="5" r="1.7"/><path d="M7.5 19.5l2.5-6.5 3.5 1 2 5.5M10 13l1.5-4.5 4.5-3M11.5 8.5l-4.5 2"/>',
  "ex-taichi":
    '<circle cx="12" cy="12" r="9"/><path d="M12 3a4.5 4.5 0 0 1 0 9 4.5 4.5 0 0 0 0 9"/><circle cx="12" cy="7.5" r="1" fill="#18211E"/><circle cx="12" cy="16.5" r="1" fill="#18211E"/>',

  // —— 力量 ——
  "ex-heavy-barbell":
    '<path d="M3 12h18"/><rect x="5" y="7" width="2.4" height="10" rx="1"/><rect x="16.6" y="7" width="2.4" height="10" rx="1"/><path d="M3 9v6M21 9v6"/>',
  "ex-squat":
    '<circle cx="12.5" cy="4.8" r="1.7"/><path d="M8.5 9.5l4-1 4 1.5M12.5 8.5l-2 5 4.5 1.5-1.5 4.5M10.5 13.5l-2.5 6"/>',
  "ex-pushup":
    '<circle cx="18.5" cy="11.5" r="1.7"/><path d="M4 17.5h16M5.5 17.5l10.5-4M15.5 13.5v4"/>',
  "ex-situp":
    '<circle cx="8" cy="7.5" r="1.7"/><path d="M4 18.5h16M7 18.5l3-6.5 4 4.5 3.5-3.5 1.5 5.5M9.5 11.5l-3.5-1.5"/>',
  "ex-plank":
    '<circle cx="18.5" cy="11" r="1.6"/><path d="M3.5 17.5h17M5 17.5l11-4.5M16 13v4.5h2.5"/>',
  "ex-pullup":
    '<path d="M4 4.5h16"/><circle cx="12" cy="9.5" r="1.7"/><path d="M8 4.5l1.5 5h5L16 4.5M12 11.2V16l-2 4M12 16l2 4"/>',
  "ex-dumbbell":
    '<path d="M7.5 16.5l9-9"/><rect x="4.5" y="13.5" width="4" height="6" rx="1" transform="rotate(-45 6.5 16.5)"/><rect x="15.5" y="4.5" width="4" height="6" rx="1" transform="rotate(-45 17.5 7.5)"/>',

  // —— 团课 ——
  "ex-aerobics":
    '<circle cx="12" cy="5" r="1.7"/><path d="M6.5 6.5L10 10h4l3.5-3.5M12 10v4.5l-3.5 5M12 14.5l3.5 5"/>',
  "ex-hiit":
    '<circle cx="12" cy="13" r="7.5"/><path d="M9.5 3h5M12 3v2.5M12.5 9l-2.5 4h3l-1.5 4"/>',
  "ex-dance":
    '<path d="M9 17.5V6.5l10-2v11"/><circle cx="6.5" cy="17.5" r="2.5"/><circle cx="16.5" cy="15.5" r="2.5"/><path d="M9 10.5l10-2"/>',
  "ex-boxing":
    '<path d="M7 15v-4.5a4.5 4.5 0 0 1 4.5-4.5H15a4 4 0 0 1 4 4v2a4 4 0 0 1-4 4H9"/><path d="M7 11.5H5.5a2 2 0 0 0 0 4H9M8 16v3.5a1 1 0 0 0 1 1h7a1 1 0 0 0 1-1V16"/>',

  // —— 球类 ——
  "ex-basketball":
    '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3v18M5.8 5.8c3.6 3.5 3.6 8.9 0 12.4M18.2 5.8c-3.6 3.5-3.6 8.9 0 12.4"/>',
  "ex-football":
    '<circle cx="12" cy="12" r="9"/><polygon points="12,8 15.6,10.6 14.2,14.8 9.8,14.8 8.4,10.6"/><path d="M12 8V3M15.6 10.6L20.5 9M14.2 14.8L17.3 19.3M9.8 14.8L6.7 19.3M8.4 10.6L3.5 9"/>',
  "ex-badminton":
    '<path d="M15.5 15.5a3 3 0 1 1 4.2-4.2l-1.4 1.4"/><path d="M14.5 14.5L5.5 10l2-2.5 5 1.5-1.5-5 2.5-2 4.5 9"/><path d="M12.5 12.5L7.5 7.5"/>',
  "ex-pingpong":
    '<circle cx="11" cy="10" r="6"/><path d="M15 14.5l4.5 4.5a1.5 1.5 0 0 1-2.1 2.1L13 16.5"/><path d="M7.5 14l6.5-6.5"/><circle cx="19" cy="6" r="2"/>',
  "ex-tennis":
    '<circle cx="12" cy="12" r="9"/><path d="M6.2 5.2a9 9 0 0 1 0 13.6M17.8 5.2a9 9 0 0 0 0 13.6"/>',
  "ex-volleyball":
    '<circle cx="12" cy="12" r="9"/><path d="M12 12c0-4.5 2-7.5 5.5-8.2M12 12c4 2.2 6.5 1.8 8.7-1.2M12 12c-3.8 2.2-5 5.5-3.5 8.5M12 12c-4.2 0-7.2-1.8-8.3-5.2M12 12c0 4.2 2.2 7 5.6 7.8"/>',
  "ex-golf":
    '<path d="M12 18V4l6.5 3.2L12 10.5"/><ellipse cx="12" cy="18.5" rx="6.5" ry="2.2"/><circle cx="7.5" cy="17.5" r="1"/>',
  "ex-bowling":
    '<circle cx="12" cy="12" r="9"/><circle cx="10" cy="8.5" r="1" fill="#18211E"/><circle cx="13.8" cy="8.5" r="1" fill="#18211E"/><circle cx="12" cy="11.5" r="1" fill="#18211E"/>',

  // —— 户外 ——
  "ex-ski":
    '<circle cx="14.5" cy="4.5" r="1.6"/><path d="M4 17.5l14 3.5a2 2 0 0 0 2.3-1.2M10.5 15l3.5-4.5-2.5-2 3-1.5 3 2.5M14.5 15.5l1.5-4M8.5 12l-4 3.5"/>',
  "ex-ice-skate":
    '<path d="M6 5h5v5.5l5.5 2a2.5 2.5 0 0 1 1.5 2.3V16H6V5z"/><path d="M4 19h15a2.5 2.5 0 0 0 2-2.5M8.5 16v3M14.5 16v3"/>',
  "ex-roller-skate":
    '<path d="M5.5 5.5h5v5l5 1.8a2.5 2.5 0 0 1 1.5 2.3V16H5.5V5.5z"/><circle cx="7.5" cy="18.5" r="1.5"/><circle cx="11.5" cy="18.5" r="1.5"/><circle cx="15.5" cy="18.5" r="1.5"/>',

  // —— 日常 ——
  "ex-walk-dog":
    '<circle cx="7.5" cy="8.5" r="1.6"/><circle cx="12" cy="6.5" r="1.6"/><circle cx="16.5" cy="8.5" r="1.6"/><circle cx="18.5" cy="12.5" r="1.4"/><path d="M7.5 15.5c0-2.5 2-4.5 4.5-4.5s4.5 2 4.5 4.5c0 2-1.5 3-3 3-.8 0-1.2-.4-1.5-.4s-.7.4-1.5.4c-1.5 0-3-1-3-3z"/>',
  "ex-stroller":
    '<path d="M4 7h2.5l2 8h8.5l2-6H8.5"/><path d="M12.5 9V4.5a4.5 4.5 0 0 1 4.5 4.5"/><circle cx="10" cy="18.5" r="1.7"/><circle cx="16" cy="18.5" r="1.7"/>',

  // —— 家务 ——
  "ex-mop":
    '<path d="M12 3v11"/><path d="M7 14h10l1.5 6H5.5L7 14zM9.5 14v6M14.5 14v6"/>',
  "ex-window-clean":
    '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M12 4v16M4 12h16M7 7.5l2 2M15.5 7v2M14.5 8h2"/>',
  "ex-cooking":
    '<path d="M5 12h14v4a4 4 0 0 1-4 4H9a4 4 0 0 1-4-4v-4z"/><path d="M3 12h18M9 8c0-1.2 1-1.5 1-3M12 8c0-1.2 1-1.5 1-3M15 8c0-1.2 1-1.5 1-3"/>',
  "ex-laundry":
    '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 7.5h16M7.5 5.2h.01M10.5 5.2h.01"/><circle cx="12" cy="14" r="4.2"/><path d="M8.5 14c1 .8 2 .8 3.5 0s2.5-.8 3.5 0"/>',
  "ex-tidy":
    '<path d="M4 9h16v9a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V9z"/><path d="M3 5.5A1.5 1.5 0 0 1 4.5 4h15A1.5 1.5 0 0 1 21 5.5V9H3V5.5zM9.5 13h5"/>',
  "ex-carry-box":
    '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z"/><path d="M12 12l8-4.5M12 12v9M12 12L4 7.5M8 5.25l8 4.5"/>',
};

const icons = Object.fromEntries(
  Object.entries(paths).map(([name, path]) => [
    name,
    `data:image/svg+xml,${encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#18211E" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${path}</svg>`
    )}`,
  ])
);

export function exerciseIconDataUri(name) {
  return icons[name] || "";
}

export const EXERCISE_ICON_NAMES = Object.keys(paths);
