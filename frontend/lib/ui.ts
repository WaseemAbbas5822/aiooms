// Status chip colours from the design system; text on them is always dark ink.
export const statusBg: Record<string, string> = {
  Pending: "#55ADEF",
  Confirmed: "#01AFF1",
  Dispatched: "#00B5B5",
  Delivered: "#DFFCF3",
  Returned: "#F44D78",
  Cancelled: "#E3EAEC",
};

export const inStockChip = "#DFFCF3";
export const money = (n: number) => `PKR ${Math.round(n).toLocaleString()}`;
