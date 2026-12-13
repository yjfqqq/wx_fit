/**
 * 系统食物缩略图匹配 + 分类兜底图标。
 *
 * 优先级（共 88 张 160x160 统一暖白棚拍实拍图）：
 * 1. 接口自带 image / image_url / imageUrl
 * 2. 精确名匹配（EXACT_THUMBNAILS）
 * 3. 调味料专属规则（避免「花生油→坚果」「玉米油→玉米」等跨类误配）
 * 4. 全品类有序关键词匹配（高特异性复合词优先于泛词）
 * 5. 系统食物按 14 分类映射代表实拍图（系统食物库 100% 实拍图覆盖）
 * 6. 自定义食物 / 已删除收藏项走分类图标占位
 */

const EXACT_THUMBNAILS = new Map([
  // 主食
  ["米饭", "rice"],
  ["糙米饭", "rice"],
  ["杂粮饭", "rice"],
  ["白粥", "porridge"],
  ["小米粥", "porridge"],
  ["皮蛋瘦肉粥", "porridge"],
  ["馒头", "mantou"],
  ["花卷", "mantou"],
  ["面条", "noodles"],
  ["挂面", "noodles"],
  ["荞麦面", "noodles"],
  ["意大利面", "noodles"],
  ["方便面", "instant-noodles"],
  ["牛肉面", "beef-noodles"],
  ["兰州拉面", "beef-noodles"],
  ["全麦面包", "bread"],
  ["白吐司", "bread"],
  ["燕麦片", "oatmeal"],
  ["玉米", "corn"],
  ["红薯", "sweet-potato"],
  ["烤红薯", "sweet-potato"],
  ["紫薯", "sweet-potato"],
  ["土豆", "potato"],
  ["水饺", "dumplings"],
  ["包子", "steamed-buns"],
  ["小笼包", "steamed-buns"],
  ["油条", "youtiao"],
  ["烧饼", "flatbread"],
  ["葱油饼", "flatbread"],
  ["手抓饼", "flatbread"],
  ["汤圆", "tangyuan"],
  ["粽子", "zongzi"],
  ["春卷", "spring-roll"],
  ["紫菜包饭", "sushi"],
  ["卤肉饭", "donburi"],
  ["猪脚饭", "donburi"],
  // 肉蛋 & 水产
  ["鸡胸肉", "chicken-breast"],
  ["香煎鸡胸肉", "chicken-breast"],
  ["鸡腿肉", "chicken-leg"],
  ["鸡翅", "chicken-leg"],
  ["炸鸡", "fried-chicken"],
  ["鸡米花", "fried-chicken"],
  ["猪里脊", "pork"],
  ["猪五花", "pork"],
  ["牛腱子", "beef"],
  ["牛腩", "beef"],
  ["牛肉馅", "beef"],
  ["鸡蛋", "egg"],
  ["水煮蛋", "egg"],
  ["番茄炒蛋", "tomato-egg"],
  ["三文鱼", "salmon"],
  ["巴沙鱼", "white-fish"],
  ["鳕鱼", "white-fish"],
  ["鲈鱼", "white-fish"],
  ["虾仁", "shrimp"],
  ["基围虾", "shrimp"],
  ["蛏子", "shellfish"],
  ["青口贝", "shellfish"],
  // 豆奶
  ["豆腐", "tofu"],
  ["嫩豆腐", "tofu"],
  ["豆浆", "soy-milk"],
  ["全脂牛奶", "milk"],
  ["低脂牛奶", "milk"],
  ["脱脂牛奶", "milk"],
  ["酸奶", "yogurt"],
  ["无糖酸奶", "yogurt"],
  ["奶酪", "cheese"],
  ["蛋白粉", "protein-powder"],
  // 蔬菜 & 水果
  ["西兰花", "broccoli"],
  ["蔬菜沙拉", "vegetable-salad"],
  ["菠菜", "leafy-greens"],
  ["生菜", "leafy-greens"],
  ["黄瓜", "cucumber"],
  ["番茄", "tomato"],
  ["圣女果", "tomato"],
  ["香菇", "mushroom"],
  ["胡萝卜", "carrot"],
  ["茄子", "eggplant"],
  ["洋葱", "onion-garlic"],
  ["莲藕", "lotus-root"],
  ["海带", "seaweed"],
  ["海苔", "seaweed"],
  ["苹果", "apple"],
  ["香蕉", "banana"],
  ["蓝莓", "blueberries"],
  ["橙子", "orange"],
  ["草莓", "strawberry"],
  ["西瓜", "watermelon"],
  ["葡萄", "grapes"],
  ["椰子", "coconut"],
  ["山竹", "tropical-fruit"],
  ["百香果", "tropical-fruit"],
  // 坚果 & 饮品 & 外卖甜品零食
  ["核桃", "nuts"],
  ["杏仁", "nuts"],
  ["腰果", "nuts"],
  ["可乐", "cola"],
  ["橙汁", "juice"],
  ["奶茶", "bubble-tea"],
  ["珍珠奶茶", "bubble-tea"],
  ["美式咖啡", "americano"],
  ["冰美式", "americano"],
  ["拿铁", "latte"],
  ["绿茶", "tea"],
  ["冰红茶", "tea"],
  ["啤酒", "beer"],
  ["红酒", "wine"],
  ["矿泉水", "water"],
  ["汉堡", "burger"],
  ["热狗", "hotdog"],
  ["披萨", "pizza"],
  ["蛋糕", "cake"],
  ["冰淇淋", "ice-cream"],
  ["巧克力", "chocolate"],
  ["黑巧克力", "chocolate"],
  ["布丁", "pudding"],
  ["月饼", "mooncake"],
  ["薯片", "chips"],
  ["爆米花", "popcorn"],
  ["麻辣烫", "hotpot"],
  ["农家小炒肉", "stir-fry"],
]);

// 调味料专属规则（高优先级，避免花生油/玉米油/猪油匹配成食材）
const CONDIMENT_RULES = [
  [/黄油/, "cheese"],
  [/油醋|蛋黄酱|千岛酱|沙拉酱|芥末酱|麻酱|芝麻酱/, "salad-dressing"],
  [/老干妈|辣椒酱|豆瓣酱|番茄沙司|番茄膏|沙茶/, "chili-sauce"],
  [/酱油|醋|蚝油|鱼露|照烧酱|生抽|老抽|油碟/, "soy-sauce"],
  [/油/, "cooking-oil"],
  [/糖|蜂蜜|枫糖|淀粉|可可粉|咖喱|肉桂|辣椒粉|胡椒|孜然|盐|味精|鸡精/, "spices"],
];

// 全品类有序关键词（复合/高特异性词排在泛词之前）
const KEYWORD_RULES = [
  // 酱汁/蘸料（可能归在外卖或火锅分类下）
  [/老干妈|辣椒酱|豆瓣酱|沙茶/, "chili-sauce"],
  [/麻酱|芝麻酱|沙拉酱/, "salad-dressing"],
  [/油碟/, "soy-sauce"],

  // 高特异性菜品 / 速食 / 外卖
  [/番茄炒蛋|西红柿炒蛋/, "tomato-egg"],
  [/火鸡面|方便面|泡面|辛拉面|干脆面|杯面|桶面|康师傅|老坛酸菜|茄皇|汤大师|汤达人|板面|红油面皮|合味道/, "instant-noodles"],
  [/牛肉面|拉面/, "beef-noodles"],
  [/燕麦|麦片/, "oatmeal"],
  [/蛋白粉|蛋白饮|淡奶油|炼乳/, "protein-powder"],
  [/奶茶|波霸|芝士茶|果茶|烧仙草|芋泥波波|杨枝甘露|奶绿|奶盖茶/, "bubble-tea"],
  [/拿铁|卡布奇诺|摩卡|澳白|馥芮白|玛奇朵|生椰/, "latte"],
  [/美式|咖啡|冷萃|黑咖|浓缩/, "americano"],
  [/豆浆|豆奶/, "soy-milk"],
  [/冰淇淋|雪糕|圣代|冰棒|刨冰|沙冰|奶昔/, "ice-cream"],
  [/双皮奶|布丁|果冻|龟苓膏|冰粉|姜撞奶|藕粉|红豆沙|绿豆沙|水果捞/, "pudding"],
  [/巧克力|士力架|可可|蛋白棒|能量棒/, "chocolate"],
  [/酸奶|优格|养乐多|乳酸菌/, "yogurt"],
  [/奶酪|芝士|干酪|马苏里拉/, "cheese"],
  [/牛奶|鲜奶|纯奶|脱脂奶|低脂奶|全脂奶|奶粉|羊奶|燕麦奶/, "milk"],
  [/椰子|椰汁|椰浆/, "coconut"],
  [/沙拉|轻食/, "vegetable-salad"],
  [/麻辣烫|麻辣香锅|火锅|冒菜|关东煮|肥牛|羊肉卷|毛肚|鸭肠|锅底|火锅丸|撒尿牛丸|钵钵鸡|串串香|麻辣拌|部队锅|寿喜锅|甜不辣|油面筋/, "hotpot"],
  [/汉堡|巨无霸|三明治|肉夹馍|帕尼尼|卷饼/, "burger"],
  [/热狗|麦满分|烤肠|火腿肠|腊肠|香肠/, "hotdog"],
  [/披萨|比萨/, "pizza"],
  [/寿司|紫菜包饭|加州卷/, "sushi"],
  [/卤肉饭|猪脚饭|咖喱饭|咖喱猪排|叉烧饭|烧鹅饭|海南鸡饭|脆皮鸡饭|盖饭|盖浇|拌饭|牛丼|亲子丼|猪排饭|蛋包饭|便当|烤肉拌饭|香干炒肉饭|小炒肉饭|辣椒炒肉饭/, "donburi"],
  [/农家小炒|辣椒炒肉|小炒肉|地三鲜|农家一碗香|夫妻肺片|木须肉|京酱肉丝|溜肉段|东坡肉|粉蒸肉|蒜泥白肉|回锅肉|红烧肉|糖醋里脊|锅包肉|梅菜扣肉|香干炒肉|花菜炒肉|干炒牛河|烤肉|鸡公煲|叉烧|烧鹅|烧鸭/, "stir-fry"],
  [/炸鸡|吮指原味鸡|烤翅|鸡米花|盐酥鸡|鸡排|鸡柳|鸡块|天妇罗|洋葱圈|炸串|凤爪|鸭锁骨|鸭翅|泡椒凤爪/, "fried-chicken"],
  [/油条|炸年糕|麻花/, "youtiao"],
  [/汤圆|麻薯|芋圆|青团|雪媚娘|大福|酒酿圆子/, "tangyuan"],
  [/粽子|肉粽|年糕|糍粑|糯米鸡|米糕|马蹄糕|桂花糕|驴打滚|豌豆黄|马拉糕|八宝饭/, "zongzi"],
  [/春卷|肠粉/, "spring-roll"],
  [/烧饼|葱油饼|手抓饼|煎饼|烙饼|锅盔|大饼|白吉馍|驴肉火烧|皮塔饼|墨西哥面饼|梅干菜肉饼|炒饼/, "flatbread"],
  [/鸡汤|鸭汤|蛋汤|蛋花汤|味增汤|泡菜汤|大酱汤|罗宋汤|蘑菇汤|丸子汤|酸辣汤|胡辣汤|绿豆汤|红豆汤|汤$/, "soup"],

  // 甜品与零食
  [/月饼|绿豆糕|绿豆饼|老婆饼|沙琪玛|蛋卷|司康|拿破仑|焦糖酥|好丽友派/, "mooncake"],
  [/蛋糕|提拉米苏|慕斯|瑞士卷|泡芙|蛋挞|甜甜圈|布朗尼|华夫|松饼|马卡龙|铜锣烧|班戟|麦芬/, "cake"],
  [/薯片|虾条|锅巴|仙贝|雪米饼|雪饼|饼干|曲奇|威化|脆片|米饼|苏打饼|脆饼|奥利奥|炸猪皮/, "chips"],
  [/爆米花|辣条|魔芋爽|大面筋/, "popcorn"],
  [/棒棒糖|软糖|棉花糖|话梅|果脯|果丹皮|柿饼|山楂/, "candy"],

  // 饮品
  [/啤酒|鸡尾酒/, "beer"],
  [/红酒|白酒|清酒|威士忌|米酒|黄酒|醪糟/, "wine"],
  [/可乐|雪碧|芬达|汽水|苏打水|气泡水|元气森林|沙士/, "cola"],
  [/橙汁|果汁|柠檬水|柠檬茶|西柚汁|芒果汁|苹果汁|酸梅汤|百香果原汁/, "juice"],
  [/绿茶|红茶|乌龙茶|花茶|菊花茶|大麦茶|凉茶|东方树叶|茶派|伯牙绝弦|姜茶|茶/, "tea"],
  [/矿泉水|运动饮料|能量饮料|蜂蜜水|红牛|脉动|维生素饮料/, "water"],

  // 主食
  [/包子|小笼包|生煎|烧麦|灌汤包|叉烧包|奶黄包|豆沙包|菜包|肉包|酱肉包/, "steamed-buns"],
  [/馒头|花卷|窝头|窝窝头|发糕|发面饼/, "mantou"],
  [/水饺|饺子|蒸饺|煎饺|锅贴|馄饨|抄手|云吞/, "dumplings"],
  [/面包|吐司|贝果|法棍|可颂|牛角包|欧包|列巴|恰巴塔|碱水/, "bread"],
  [/粥/, "porridge"],
  [/米饭|炒饭|焖饭|烩饭|煲仔饭|手抓饭|饭团|饭包|大米|糯米|糙米|黑米|小米|高粱米|大麦|藜麦|红豆饭|荞麦饭/, "rice"],
  [/红薯|紫薯|地瓜|番薯|白薯|山药|芋头/, "sweet-potato"],
  [/土豆|马铃薯|薯条|薯角|薯饼/, "potato"],
  [/玉米/, "corn"],
  [/面条|挂面|炒面|拌面|凉面|冷面|热干面|炸酱面|担担面|打卤面|阳春面|刀削面|油泼面|荞麦面|乌冬|意面|意大利面|烩面|焖面|肉丝面|小面|豌杂面|酸汤面|臊子面|米粉|米线|螺蛳粉|酸辣粉|肥肠粉|河粉|宽粉|粉丝|粿条|凉皮|米皮|擀面皮|烤冷面|小麦面粉/, "noodles"],

  // 肉蛋水产豆制品
  [/鸡胸/, "chicken-breast"],
  [/鸡蛋|鸭蛋|鹅蛋|鹌鹑蛋|水煮蛋|水波蛋|欧姆蛋|煎蛋|荷包蛋|茶叶蛋|卤蛋|皮蛋|咸蛋|蒸蛋|蛋羹|蛋清|蛋黄|玉子烧|滑蛋/, "egg"],
  [/鸡腿|鸡翅|鸡爪|鸡肉|鸡肝|鸡胗|鸡心|鸡叉骨|烤鸡|白切鸡|口水鸡|宫保鸡|豉油鸡|盐焗鸡|手撕鸡|棒棒鸡|三杯鸡|葱油鸡|辣子鸡|大盘鸡|小鸡炖|照烧鸡|鸭肉|烤鸭|鸭腿|鸭脖|鸭血|鸭肝|鹅肉|乳鸽/, "chicken-leg"],
  [/牛腱|牛腩|牛排|牛肉|牛柳|牛百叶|牛筋|牛蹄筋|牛舌|牛肚|牛肝|牛后腿|酱牛|羊排|羊肉|羊腿|羊肉串|黄喉/, "beef"],
  [/猪肉|猪里脊|猪五花|猪蹄|猪肝|猪肚|猪耳|猪排|猪后腿|猪外脊|排骨|培根|火腿|午餐肉|腊肉|肉松|猪肉脯|肉丸|贡丸|狮子头/, "pork"],
  [/三文鱼/, "salmon"],
  [/虾|蟹|龙虾|皮皮虾|小龙虾|虾滑|虾饺/, "shrimp"],
  [/蛏子|海螺|青口贝|扇贝|生蚝|牡蛎|蛤蜊|花甲|鲍鱼/, "shellfish"],
  [/海带|紫菜|海苔|裙带菜/, "seaweed"],
  [/鱼|鱿鱼|墨鱼|章鱼|海参|带鱼|鳕鱼|鲈鱼|鲫鱼|草鱼|鳗鱼|金枪鱼|秋刀鱼|青花鱼|多春鱼/, "white-fish"],
  [/豆腐|豆干|豆皮|腐竹|千张|素鸡|百叶|豆泡|腐乳/, "tofu"],
  [/红豆|绿豆|黄豆|黑豆|毛豆|鹰嘴豆|小扁豆|红腰豆|豌豆|蚕豆/, "beans"],

  // 蔬果与坚果
  [/茄子/, "eggplant"],
  [/洋葱|红葱头|小葱|大葱|大蒜|生姜|糖蒜/, "onion-garlic"],
  [/莲藕|藕片|荸荠|菱角|牛蒡|凉薯|魔芋|豆芽|绿豆芽|佛手瓜|苤蓝/, "lotus-root"],
  [/甜椒|青椒|彩椒|尖椒|辣椒/, "bell-pepper"],
  [/西兰花|菜花|花椰菜/, "broccoli"],
  [/黄瓜|青瓜|丝瓜|苦瓜|冬瓜|西葫芦|节瓜/, "cucumber"],
  [/番茄|西红柿|圣女果|小番茄/, "tomato"],
  [/香菇|金针菇|杏鲍菇|平菇|口蘑|茶树菇|草菇|海鲜菇|蟹味菇|猴头菇|白玉菇|舞茸|大褐菇|木耳|银耳|菌/, "mushroom"],
  [/胡萝卜|白萝卜|青萝卜|甜菜根|南瓜|贝贝南瓜/, "carrot"],
  [/菠菜|生菜|油麦菜|小白菜|大白菜|白菜|娃娃菜|卷心菜|包菜|圆白菜|甘蓝|芹菜|西芹|韭菜|韭黄|空心菜|芥蓝|芥菜|芦笋|秋葵|菜心|茼蒿|上海青|油菜|青菜|时蔬|豆角|豇豆|四季豆|荷兰豆|蒜苔|蒜苗|莴笋|竹笋|冬笋|苋菜|荠菜|香菜|苦苣|西洋菜|马齿苋|酸菜|雪菜|榨菜|泡菜|咸菜/, "leafy-greens"],
  [/苹果|雪梨|香梨|鸭梨|贡梨|梨/, "apple"],
  [/香蕉|芭蕉|大蕉/, "banana"],
  [/蓝莓|黑莓|黑加仑|桑葚|树莓|蔓越莓/, "blueberries"],
  [/草莓|樱桃|车厘子/, "strawberry"],
  [/橙|橘|桔|柑|柚|柠檬|青柠|金桔|沃柑|砂糖橘|丑橘/, "orange"],
  [/西瓜|哈密瓜|甜瓜|蜜瓜|香瓜|火龙果|木瓜|芒果|猕猴桃|奇异果|桃|油桃|水蜜桃|杏|柿子|石榴|菠萝|凤梨|榴莲|荔枝|龙眼|桂圆|牛油果/, "watermelon"],
  [/山竹|枇杷|百香果|莲雾|释迦|酸角/, "tropical-fruit"],
  [/葡萄|提子|无花果|李子|西梅|杨梅|红枣|枣/, "grapes"],
  [/核桃|杏仁|巴旦木|腰果|花生|瓜子|葵花籽|南瓜籽|开心果|夏威夷果|碧根果|松子|榛子|芝麻|奇亚籽|亚麻籽|坚果|板栗|栗子|莲子/, "nuts"],
];

// 系统食物分类兜底实拍图：保证 1,459 种系统食物 100% 均有风格统一的实拍图
const CATEGORY_FALLBACK_IMAGE = {
  主食: "rice",
  肉蛋: "stir-fry",
  水产: "white-fish",
  蔬菜: "leafy-greens",
  水果: "tropical-fruit",
  豆奶: "beans",
  饮料: "tea",
  坚果: "nuts",
  零食: "popcorn",
  甜品: "cake",
  外卖: "donburi",
  火锅: "hotpot",
  速食: "instant-noodles",
  调味料: "spices",
};

/**
 * 解析食物缩略图路径：
 * 1. 接口自带 image / image_url / imageUrl
 * 2. 仅对系统食物启用本地 88 张实拍缩略图（自定义食物保持图标占位，避免同名误配）
 */
export function resolveFoodImage(food, source) {
  const direct = food && (food.image || food.image_url || food.imageUrl);
  if (direct) return direct;
  if (source !== "system" || !food || food.missing) return "";

  const name = String(food.name || "").trim();
  if (!name) return "";

  const exact = EXACT_THUMBNAILS.get(name);
  if (exact) return `/static/foods/${exact}.jpg`;

  if (food.category === "调味料") {
    for (const [pattern, slug] of CONDIMENT_RULES) {
      if (pattern.test(name)) return `/static/foods/${slug}.jpg`;
    }
    return `/static/foods/${CATEGORY_FALLBACK_IMAGE["调味料"]}.jpg`;
  }

  for (const [pattern, slug] of KEYWORD_RULES) {
    if (pattern.test(name)) return `/static/foods/${slug}.jpg`;
  }

  const catFallback = CATEGORY_FALLBACK_IMAGE[food.category];
  return catFallback ? `/static/foods/${catFallback}.jpg` : "";
}

const CATEGORY_PLACEHOLDERS = {
  主食: { icon: "rice-bowl", color: "var(--icon-food)", bg: "var(--icon-food-bg)" },
  肉蛋: { icon: "meat", color: "var(--icon-danger)", bg: "var(--color-danger-soft)" },
  水产: { icon: "drop", color: "var(--icon-exercise)", bg: "var(--color-exercise-soft)" },
  蔬菜: { icon: "sparkles", color: "var(--brand)", bg: "var(--brand-tint)" },
  水果: { icon: "meal-sun", color: "var(--icon-warn)", bg: "var(--amber-tint)" },
  豆奶: { icon: "cheese", color: "var(--icon-water)", bg: "var(--color-water-soft)" },
  饮料: { icon: "drop", color: "var(--icon-water)", bg: "var(--color-water-soft)" },
  坚果: { icon: "meal-cookie", color: "var(--icon-warn)", bg: "var(--amber-tint)" },
  零食: { icon: "meal-cookie", color: "var(--icon-food)", bg: "var(--icon-food-bg)" },
  甜品: { icon: "meal-cookie", color: "var(--color-fat)", bg: "var(--color-danger-soft)" },
  外卖: { icon: "tools-kitchen-2", color: "var(--icon-food)", bg: "var(--icon-food-bg)" },
  火锅: { icon: "flame", color: "var(--icon-danger)", bg: "var(--color-danger-soft)" },
  速食: { icon: "bolt", color: "var(--icon-warn)", bg: "var(--amber-tint)" },
  调味料: { icon: "tools-kitchen-2", color: "var(--ink-2)", bg: "var(--surface-2)" },
};

const CUSTOM_PLACEHOLDER = {
  icon: "tools-kitchen-2",
  color: "var(--icon-warn)",
  bg: "var(--amber-tint)",
};

const DEFAULT_PLACEHOLDER = {
  icon: "tools-kitchen-2",
  color: "var(--icon-food)",
  bg: "var(--icon-food-bg)",
};

/** 自定义食物或异常缺省条目无图时的分类占位图标与配色 */
export function resolveFoodPlaceholder(category, isCustom = false) {
  if (isCustom) return CUSTOM_PLACEHOLDER;
  return CATEGORY_PLACEHOLDERS[category] || DEFAULT_PLACEHOLDER;
}
