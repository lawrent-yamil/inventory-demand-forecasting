const money = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const number = new Intl.NumberFormat("en-US");
const shortDate = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", timeZone: "UTC" });

export const formatMoney = (value: string | number) => money.format(Number(value));
export const formatNumber = (value: number) => number.format(value);
export const formatPercent = (value: number) => `${(value * 100).toFixed(1)}%`;
export const formatShortDate = (iso: string) => shortDate.format(new Date(`${iso}T00:00:00Z`));
