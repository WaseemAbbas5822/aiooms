import { Order, getMe } from "@/lib/api";

const esc = (t: string | number) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const pkr = (n: number) => `PKR ${n.toLocaleString("en-PK")}`;

// Opens the window first (inside the click, so it is not blocked), then fills it once the shop name arrives.
export function printSlip(o: Order) {
  const w = window.open("", "_blank", "width=560,height=800");
  if (!w) return;
  w.document.write("<p style='font-family:sans-serif;padding:24px'>Preparing slip...</p>");
  getMe()
    .then((m) => m.shop_name, () => "")
    .then((shop) => {
      const date = new Date().toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
      const variant = o.variant_label.replace(/^- \/ -$/, "").replace(/^- \/ /, "").replace(/ \/ -$/, "");
      const track = [o.courier, o.tracking_number].filter(Boolean).join(" · ");
      const row = (k: string, v: string) => `<tr><td class="k">${k}</td><td>${v}</td></tr>`;
      w.document.open();
      w.document.write(`<!doctype html><html><head><meta charset="utf-8"><title>Order #${o.id}</title><style>
        @page { size: A5; margin: 10mm }
        * { box-sizing: border-box }
        body { font: 14px/1.5 system-ui, "Segoe UI", sans-serif; color: #021F28; margin: 0; padding: 24px; background: #fff }
        .slip { border: 2px solid #021F28; border-radius: 14px; overflow: hidden }
        header { background: #021F28; color: #DFFCF3; padding: 16px 20px; display: flex; justify-content: space-between; align-items: center }
        header b { font-size: 20px; letter-spacing: -.01em }
        header span { font-size: 12px; opacity: .85; text-align: right }
        section { padding: 14px 20px; border-top: 1px dashed #6B7B81 }
        section:first-of-type { border-top: 0 }
        h4 { margin: 0 0 6px; font-size: 11px; letter-spacing: .08em; color: #5C6B70; text-transform: uppercase }
        .to { font-size: 18px; font-weight: 700 }
        table { width: 100%; border-collapse: collapse }
        td { padding: 6px 0; vertical-align: top }
        td.k { color: #5C6B70; width: 34% }
        .items th { text-align: left; font-size: 11px; color: #5C6B70; border-bottom: 1px solid #021F28; padding-bottom: 4px }
        .items td { border-bottom: 1px solid #E3EAEC }
        .r { text-align: right }
        .cod { background: #DFFCF3; display: flex; justify-content: space-between; align-items: baseline; padding: 16px 20px; border-top: 2px solid #021F28 }
        .cod span { font-size: 12px; font-weight: 700; letter-spacing: .06em }
        .cod b { font-size: 28px }
        footer { text-align: center; font-size: 11px; color: #5C6B70; padding: 10px }
      </style></head><body><div class="slip">
        <header><b>${esc(shop || "Order slip")}</b><span>Order #${o.id}<br>${date}</span></header>
        <section><h4>Deliver to</h4>
          <div class="to">${esc(o.customer_name)}</div>
          <div>${esc(o.address || "Address not provided")}</div>
          <div><b>${esc(o.customer_contact || "No phone")}</b></div>
        </section>
        <section><table class="items"><thead><tr><th>ITEM</th><th class="r">QTY</th><th class="r">PRICE</th><th class="r">TOTAL</th></tr></thead>
          <tbody><tr><td>${esc(o.product_title)}${variant ? `<br><small>${esc(variant)}</small>` : ""}</td>
          <td class="r">${o.quantity}</td><td class="r">${pkr(o.unit_price)}</td><td class="r">${pkr(o.total)}</td></tr></tbody></table></section>
        <section><table>${row("Payment", "Cash on delivery")}${row("Status", esc(o.status))}${track ? row("Courier", esc(track)) : ""}</table></section>
        <div class="cod"><span>CASH TO COLLECT</span><b>${pkr(o.total)}</b></div>
        <footer>Thank you for shopping with ${esc(shop || "us")}</footer>
      </div></body></html>`);
      w.document.close();
      w.focus();
      w.print();
    });
}
