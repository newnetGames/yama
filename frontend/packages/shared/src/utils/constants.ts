/** 身份类型中文名映射。 */
export const IDENTITY_MAP: Record<number, string> = {
  1: '人类',
  2: '动物',
  3: '植物',
  4: '微生物',
};

/** 身份类型主题色（十六进制），用于卡片/标签配色。 */
export const IDENTITY_COLORS: Record<number, string> = {
  1: '#1677ff', // 人类 - 蓝
  2: '#52c41a', // 动物 - 绿
  3: '#389e0d', // 植物 - 叶绿
  4: '#fa8c16', // 微生物 - 橙
};

/** 用户状态中文名映射。 */
export const USER_STATUS_MAP: Record<number, string> = {
  1: '活跃',
  2: '待勾魂',
  3: '已死亡',
  4: '封禁',
};
