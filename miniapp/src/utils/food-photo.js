// 照片经统一 API 以 JSON base64 发送，预留 JSON 字段与请求包装空间。
export const MAX_PHOTO_BASE64 = 90 * 1024;

function readBase64(filePath) {
  return new Promise((resolve, reject) => {
    wx.getFileSystemManager().readFile({
      filePath, encoding: "base64",
      success: (res) => resolve(res.data), fail: reject,
    });
  });
}

export async function prepareFoodPhoto(src) {
  if (typeof wx === "undefined" || !wx.getFileSystemManager) {
    throw new Error("请在微信小程序中使用拍照识别");
  }
  const info = await new Promise((resolve, reject) => {
    uni.getImageInfo({ src, success: resolve, fail: reject });
  });
  // 每次从原图压缩，避免反复压缩损失细节；最长边限制保持纵横比。
  for (const [edge, quality] of [[960, 75], [800, 60], [640, 50], [480, 40], [320, 35]]) {
    const size = Math.min(edge, Math.max(info.width, info.height));
    const dimensions = info.width >= info.height
      ? { compressedWidth: size } : { compressedHeight: size };
    const path = await new Promise((resolve, reject) => {
      uni.compressImage({ src, ...dimensions, quality,
        success: (res) => resolve(res.tempFilePath), fail: reject });
    });
    const base64 = await readBase64(path);
    if (base64 && base64.length <= MAX_PHOTO_BASE64) return base64;
  }
  throw new Error("照片压缩后仍过大，请靠近食物重新拍照");
}

// 仅作去重标识，不是安全令牌；在第一次保存时生成并在重试时复用。
export function photoRequestId() {
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
    const r = Math.floor(Math.random() * 16);
    return (c === "x" ? r : (r & 3) | 8).toString(16);
  });
}

export function photoCalories(item) {
  return Math.round(Number(item.amount_g) * Number(item.calories_per_100g) / 10) / 10;
}

export function validPhotoFood(item) {
  const grams = Number(item.amount_g);
  const density = Number(item.calories_per_100g);
  return Boolean(item.name.trim()) && item.name.trim().length <= 64
    && item.amount_g !== "" && Number.isFinite(grams) && grams >= 1 && grams <= 5000
    && item.calories_per_100g !== "" && Number.isFinite(density) && density >= 0 && density <= 1000;
}
