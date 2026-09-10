<template>
  <image
    class="app-icon"
    :class="customClass"
    :src="src"
    :style="iconStyle"
    mode="aspectFit"
    :aria-hidden="decorative"
  />
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  name: { type: String, required: true },
  size: { type: [Number, String], default: 48 },
  variant: { type: String, default: "default" },
  customClass: { type: String, default: "" },
  decorative: { type: Boolean, default: true },
});

const src = computed(() => `/static/icons/${props.name}_${props.variant}.png`);
const iconStyle = computed(() => {
  const value = String(props.size);
  const size = /[a-z%]/i.test(value) ? value : `${value}rpx`;
  return { width: size, height: size };
});
</script>

<style scoped>
.app-icon {
  display: block;
  flex-shrink: 0;
}
</style>
