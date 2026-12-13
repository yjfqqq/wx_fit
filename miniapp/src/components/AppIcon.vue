<template>
  <view
    class="app-icon"
    :class="customClass"
    :style="iconStyle"
    :aria-hidden="decorative"
  />
</template>

<script setup>
import { computed } from "vue";
import { iconDataUri } from "@/icons";
import { chatIconDataUri } from "@/icons/chat";
import { exerciseIconDataUri } from "@/icons/exercise";

const props = defineProps({
  name: { type: String, required: true },
  size: { type: [Number, String], default: 48 },
  /**
   * v3：颜色由使用环境传入，不由图标文件决定。
   * 例：<AppIcon name="droplet" color="var(--icon-water)" />
   * 不传时按 variant 映射，默认 var(--icon-neutral)。
   */
  color: { type: String, default: "" },
  /**
   * 旧字段，仅作兼容。新代码请直接传 color。
   * v3 映射：功能色只属于图标，因此 variant → 对应的 --icon-* 令牌。
   */
  variant: { type: String, default: "default" },
  customClass: { type: String, default: "" },
  decorative: { type: Boolean, default: true },
});

const VARIANT_COLOR = {
  default: "var(--icon-neutral)",
  brand: "var(--brand-600)",
  white: "var(--on-brand)",
  green: "var(--icon-weight)",
  cyan: "var(--color-exercise)",
  azure: "var(--icon-water)",
  blue: "var(--color-exercise)",
  amber: "var(--icon-warn)",
  "amber-deep": "var(--icon-warn)",
  danger: "var(--icon-danger)",
  food: "var(--icon-food)",
  meal: "var(--icon-food)",
  energy: "var(--icon-food)",
  water: "var(--icon-water)",
  sport: "var(--icon-exercise)",
  carb: "var(--color-carb)",
  fat: "var(--color-fat)",
  protein: "var(--color-protein)",
};

const uri = computed(
  () => iconDataUri(props.name) || chatIconDataUri(props.name) || exerciseIconDataUri(props.name)
);
const finalColor = computed(
  () => props.color || VARIANT_COLOR[props.variant] || "var(--icon-neutral)"
);
const iconStyle = computed(() => {
  const value = String(props.size);
  const size = /[a-z%]/i.test(value) ? value : `${value}rpx`;
  return {
    width: size,
    height: size,
    "--icon-src": `url("${uri.value}")`,
    "--icon-color": finalColor.value,
  };
});
</script>

<style scoped>
.app-icon {
  display: block;
  flex-shrink: 0;
  /* 兜底：不支持 mask 时直接显示内联 PNG data URI（原 PNG 源文件归档于 miniapp/assets/icons/）。 */
  background-image: var(--icon-src);
  background-size: 100% 100%;
  background-repeat: no-repeat;
  background-position: center;
}

@supports ((-webkit-mask-image: url("")) or (mask-image: url(""))) {
  .app-icon {
    background-image: none;
    background-color: var(--icon-color);
    -webkit-mask-image: var(--icon-src);
    mask-image: var(--icon-src);
    -webkit-mask-size: 100% 100%;
    mask-size: 100% 100%;
    -webkit-mask-repeat: no-repeat;
    mask-repeat: no-repeat;
    -webkit-mask-position: center;
    mask-position: center;
  }
}
</style>
