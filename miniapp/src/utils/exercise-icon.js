/**
 * 运动名称 → AppIcon 图标名映射。
 * 精准覆盖后端全部 53 种系统运动（每项均有专属图标，零撞车），
 * 并提供有序关键词兜底以兼容自定义或扩展运动名。
 */

const EXACT_EXERCISE_ICONS = new Map([
  // 步行 (4)
  ["走路(慢)", "walk"],
  ["走路(快)", "ex-brisk-walk"],
  ["爬楼梯", "ex-stairs"],
  ["爬山", "ex-mountain"],
  // 跑步 (4)
  ["跑步(慢)", "run"],
  ["跑步(中速)", "ex-run-mid"],
  ["跑步(快)", "ex-sprint"],
  ["快走竞走", "ex-race-walk"],
  // 骑行 (3)
  ["骑行(休闲)", "bike"],
  ["骑行(中等)", "ex-road-bike"],
  ["动感单车", "ex-spin-bike"],
  // 游泳 (3)
  ["游泳(自由泳)", "swimming"],
  ["游泳(蛙泳)", "ex-breaststroke"],
  ["游泳(仰泳)", "ex-backstroke"],
  // 器械 (4)
  ["跳绳", "ex-jump-rope"],
  ["椭圆机", "ex-elliptical"],
  ["划船机", "ex-rowing"],
  ["跑步机", "ex-treadmill"],
  // 柔韧 (4)
  ["瑜伽", "ex-yoga"],
  ["普拉提", "ex-pilates"],
  ["拉伸", "ex-stretch"],
  ["太极拳", "ex-taichi"],
  // 力量 (8)
  ["力量训练(中)", "barbell"],
  ["力量训练(大)", "ex-heavy-barbell"],
  ["深蹲", "ex-squat"],
  ["俯卧撑", "ex-pushup"],
  ["仰卧起坐", "ex-situp"],
  ["平板支撑", "ex-plank"],
  ["引体向上", "ex-pullup"],
  ["哑铃训练", "ex-dumbbell"],
  // 团课 (4)
  ["健身操", "ex-aerobics"],
  ["HIIT", "ex-hiit"],
  ["跳舞", "ex-dance"],
  ["拳击", "ex-boxing"],
  // 球类 (8)
  ["篮球", "ex-basketball"],
  ["足球", "ex-football"],
  ["羽毛球", "ex-badminton"],
  ["乒乓球", "ex-pingpong"],
  ["网球", "ex-tennis"],
  ["排球", "ex-volleyball"],
  ["高尔夫", "ex-golf"],
  ["保龄球", "ex-bowling"],
  // 户外 (3)
  ["滑雪", "ex-ski"],
  ["滑冰", "ex-ice-skate"],
  ["轮滑", "ex-roller-skate"],
  // 日常 (2)
  ["遛狗", "ex-walk-dog"],
  ["遛娃", "ex-stroller"],
  // 家务 (6)
  ["拖地", "ex-mop"],
  ["擦窗", "ex-window-clean"],
  ["做饭", "ex-cooking"],
  ["洗衣服", "ex-laundry"],
  ["整理房间", "ex-tidy"],
  ["搬重物", "ex-carry-box"],
]);

const KEYWORD_EXERCISE_ICONS = [
  [/跑步机/, "ex-treadmill"],
  [/跳绳/, "ex-jump-rope"],
  [/椭圆机/, "ex-elliptical"],
  [/划船/, "ex-rowing"],
  [/动感单车/, "ex-spin-bike"],
  [/楼梯|台阶/, "ex-stairs"],
  [/爬山|登山|徒步/, "ex-mountain"],
  [/竞走/, "ex-race-walk"],
  [/冲刺|快跑/, "ex-sprint"],
  [/跑步|慢跑|越野跑|马拉松/, "run"],
  [/快走|健步走/, "ex-brisk-walk"],
  [/走|散步|步行/, "walk"],
  [/骑|单车|自行车/, "bike"],
  [/蛙泳/, "ex-breaststroke"],
  [/仰泳/, "ex-backstroke"],
  [/游|泳/, "swimming"],
  [/瑜伽/, "ex-yoga"],
  [/普拉提/, "ex-pilates"],
  [/拉伸|热身|放松/, "ex-stretch"],
  [/太极|八段锦/, "ex-taichi"],
  [/深蹲/, "ex-squat"],
  [/俯卧撑/, "ex-pushup"],
  [/仰卧起坐|卷腹/, "ex-situp"],
  [/平板支撑/, "ex-plank"],
  [/引体向上/, "ex-pullup"],
  [/哑铃/, "ex-dumbbell"],
  [/力量|举铁|杠铃|硬拉|卧推/, "barbell"],
  [/HIIT|高强度|间歇/i, "ex-hiit"],
  [/拳击|搏击|散打|泰拳/, "ex-boxing"],
  [/舞|尊巴|爵士/, "ex-dance"],
  [/操|有氧/, "ex-aerobics"],
  [/篮球/, "ex-basketball"],
  [/足球/, "ex-football"],
  [/羽毛球/, "ex-badminton"],
  [/乒乓球/, "ex-pingpong"],
  [/网球/, "ex-tennis"],
  [/排球/, "ex-volleyball"],
  [/高尔夫/, "ex-golf"],
  [/保龄球/, "ex-bowling"],
  [/滑雪/, "ex-ski"],
  [/滑冰|溜冰/, "ex-ice-skate"],
  [/轮滑|滑板/, "ex-roller-skate"],
  [/遛狗/, "ex-walk-dog"],
  [/遛娃|带娃/, "ex-stroller"],
  [/拖地|扫地/, "ex-mop"],
  [/擦窗|擦地|擦/, "ex-window-clean"],
  [/做饭|炒菜|下厨/, "ex-cooking"],
  [/洗衣|晾衣/, "ex-laundry"],
  [/整理|收纳|打扫/, "ex-tidy"],
  [/搬|提重物/, "ex-carry-box"],
];

export function exIconOf(name) {
  const n = String(name || "").trim();
  if (!n) return "activity";
  const exact = EXACT_EXERCISE_ICONS.get(n);
  if (exact) return exact;
  for (const [pattern, icon] of KEYWORD_EXERCISE_ICONS) {
    if (pattern.test(n)) return icon;
  }
  return "activity";
}
