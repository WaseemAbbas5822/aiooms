"use client";
import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Shell from "@/components/Shell";
import Icon from "@/components/Icon";
import SafeImg from "@/components/SafeImg";
import { Product, listProducts } from "@/lib/api";
import { money } from "@/lib/ui";

const total = (p: Product) => p.variants.reduce((n, v) => n + v.stock, 0);
const state = (p: Product) => (p.variants.length > 0 && total(p) === 0 ? "out" : p.low_stock ? "low" : "in");
const label = { in: "In stock", low: "Running low", out: "Sold out" };
const chipBg = { in: "#DFFCF3", low: "#F44D78", out: "#E3EAEC" };

function variantText(p: Product) {
  const n = (f: "size" | "colour") => new Set(p.variants.map((v) => v[f]).filter(Boolean)).size;
  const parts = [n("size") && `${n("size")} ${n("size") === 1 ? "size" : "sizes"}`, n("colour") && `${n("colour")} ${n("colour") === 1 ? "colour" : "colours"}`];
  return parts.filter(Boolean).join(" · ") || "Single option";
}

export default function ProductsPage() {
  const router = useRouter();
  const [products, setProducts] = useState<Product[] | null>(null);
  const [error, setError] = useState("");
  const [q, setQ] = useState("");
  const [filter, setFilter] = useState("all");

  useEffect(() => {
    if (!localStorage.getItem("token")) {
      router.replace("/login");
      return;
    }
    listProducts()
      .then(setProducts)
      .catch((err: Error) => (err.message === "UNAUTHORIZED" ? router.replace("/login") : setError(err.message)));
  }, [router]);

  const shown = useMemo(
    () => (products ?? []).filter((p) => p.title.toLowerCase().includes(q.toLowerCase()) && (filter === "all" || state(p) === filter)),
    [products, q, filter]
  );
  const all = products ?? [];

  return (
    <Shell>
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="m-0 text-[28px] font-bold leading-[34px]">Products</h1>
          <p className="mut mb-0 mt-1 text-[15px]">
            {all.length} products · {all.filter((p) => state(p) === "low").length} running low · {all.filter((p) => state(p) === "out").length} sold out
          </p>
        </div>
        <Link className="btn p" href="/products/edit"><Icon name="plus" /> Add product</Link>
      </header>

      <div className="flex flex-wrap gap-3">
        <div className="max-w-[420px] flex-[1_1_280px]">
          <label className="sr" htmlFor="q">Search products</label>
          <input className="inp" id="q" type="search" placeholder="Search products" value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <div className="flex-[0_0_200px]">
          <label className="sr" htmlFor="f">Stock filter</label>
          <select className="inp" id="f" value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="all">All stock</option>
            <option value="in">In stock</option>
            <option value="low">Running low</option>
            <option value="out">Sold out</option>
          </select>
        </div>
      </div>

      {error && <p role="alert" className="m-0 rounded-lg bg-[#FFE4EB] p-3 text-sm">{error}</p>}

      <section className="card !p-2 pb-1">
        {products && all.length === 0 ? (
          <p className="mut p-6 text-center">No products yet. Add your first one, or import a CSV in Settings.</p>
        ) : (
          <div className="overflow-x-auto">
            <table>
              <thead><tr><th>PRODUCT</th><th>VARIANTS</th><th>PRICE</th><th>STOCK</th><th>STATUS</th><th /></tr></thead>
              <tbody>
                {shown.map((p) => {
                  const s = state(p);
                  const low = p.variants.find((v) => v.stock <= p.low_stock_level && v.stock > 0);
                  return (
                    <tr key={p.id}>
                      <td>
                        <div className="flex items-center gap-3">
                          <span className="inline-flex h-12 w-12 flex-none items-center justify-center overflow-hidden rounded-lg bg-[#DFFCF3] text-[#5C6B70]">
                            <SafeImg src={p.image_url} size={20} />
                          </span>
                          <span>
                            <span className="block font-semibold">{p.title}</span>
                            {s === "low" && low && (
                              <span className="mut text-[13px]">{[low.size, low.colour].filter(Boolean).join(" / ") || "Stock"}: {low.stock} left</span>
                            )}
                          </span>
                        </div>
                      </td>
                      <td>{variantText(p)}</td>
                      <td>{money(p.price)}</td>
                      <td>{total(p)}</td>
                      <td><span className="chip" style={{ background: chipBg[s], border: s === "in" ? "1px solid #6B7B81" : undefined }}>{label[s]}</span></td>
                      <td><Link className="btn s" href={`/products/edit?id=${p.id}`} style={{ height: 36 }}>Edit</Link></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <p className="mut m-0 text-[13px]">
        Showing {shown.length} of {all.length} products. Alerts fire when any variant is at or below that product&apos;s low-stock level.
      </p>
    </Shell>
  );
}
