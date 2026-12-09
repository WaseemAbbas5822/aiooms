"use client";
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import Shell from "@/components/Shell";
import Icon from "@/components/Icon";
import SafeImg from "@/components/SafeImg";
import { ProductInput, createProduct, deleteProduct, listProducts, updateProduct, uploadImage } from "@/lib/api";
import { money } from "@/lib/ui";

const empty: ProductInput = {
  title: "",
  description: "",
  price: 0,
  image_url: "",
  low_stock_level: 5,
  variants: [{ size: "", colour: "", stock: 0 }],
};

const SIZES: Record<string, string[]> = {
  "Pieces": ["1 piece", "2 pieces", "3 pieces", "Pack of 6", "1 dozen"],
  "Weight": ["250 g", "500 g", "1 kg", "1 lb", "2 lb", "5 lb"],
  "Volume": ["250 ml", "500 ml", "1 litre"],
  "Clothing": ["XS", "S", "M", "L", "XL", "XXL", "Free size"],
  "Shoes": ["6", "7", "8", "9", "10", "11"],
};

function SizeSelect({ id, value, onChange }: { id: string; value: string; onChange: (v: string) => void }) {
  const [other, setOther] = useState(false);
  if (other)
    return <input className="inp" id={id} autoFocus placeholder="Type a size or unit" value={value} onChange={(e) => onChange(e.target.value)} style={{ minWidth: 130 }} />;
  return (
    <select className="inp" id={id} value={value} style={{ minWidth: 130 }}
      onChange={(e) => {
        if (e.target.value !== "__other") return onChange(e.target.value);
        setOther(true);
        onChange("");
      }}>
      <option value="">None</option>
      {/* keeps a previously typed size selectable */}
      {value && !Object.values(SIZES).flat().includes(value) && <option value={value}>{value}</option>}
      {Object.entries(SIZES).map(([group, list]) => (
        <optgroup key={group} label={group}>{list.map((o) => <option key={o} value={o}>{o}</option>)}</optgroup>
      ))}
      <option value="__other">Other (type it)...</option>
    </select>
  );
}

function Editor() {
  const router = useRouter();
  const id = Number(useSearchParams().get("id")) || null;
  const [form, setForm] = useState<ProductInput>(empty);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!localStorage.getItem("token")) {
      router.replace("/login");
      return;
    }
    if (!id) return;
    listProducts()
      .then((all) => {
        const p = all.find((x) => x.id === id);
        if (!p) return setError("Product not found");
        // keep each variant's id so orders still point at it and stock is restored correctly
        setForm({ title: p.title, description: p.description, price: p.price, image_url: p.image_url,
          low_stock_level: p.low_stock_level, variants: p.variants });
      })
      .catch((err: Error) => (err.message === "UNAUTHORIZED" ? router.replace("/login") : setError(err.message)));
  }, [id, router]);

  const fail = (err: unknown) => {
    const m = (err as Error).message;
    if (m === "UNAUTHORIZED") router.replace("/login");
    else if (m.includes("Free plan")) router.push("/pricing?reason=limit");
    else setError(m);
  };

  function setVariant(i: number, patch: Partial<ProductInput["variants"][number]>) {
    setForm({ ...form, variants: form.variants.map((v, n) => (n === i ? { ...v, ...patch } : v)) });
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    const payload: ProductInput = {
      ...form,
      price: Number(form.price) || 0,
      low_stock_level: Number(form.low_stock_level) || 0,
      variants: form.variants.map((v) => ({ id: v.id, size: v.size, colour: v.colour, stock: Number(v.stock) || 0 })),
    };
    try {
      if (id) await updateProduct(id, payload);
      else await createProduct(payload);
      router.push("/products");
    } catch (err) {
      fail(err);
      setBusy(false);
    }
  }

  async function remove() {
    if (!id || !confirm("Delete this product? Old orders keep their details.")) return;
    try {
      await deleteProduct(id);
      router.push("/products");
    } catch (err) {
      fail(err);
    }
  }

  const totalStock = form.variants.reduce((n, v) => n + (Number(v.stock) || 0), 0);
  const names = form.variants.map((v) => [v.size, v.colour].filter(Boolean).join(" ")).filter(Boolean);

  return (
    <Shell>
      <form onSubmit={save} className="flex flex-col gap-6">
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link href="/products" className="inline-flex items-center gap-1.5 text-sm font-semibold !text-[#4D67A5] no-underline">
              <Icon name="back" size={18} /> Products
            </Link>
            <h1 className="mb-0 mt-2 text-[28px] font-bold leading-[34px]">{id ? form.title || "Edit product" : "New product"}</h1>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link className="btn s" href="/products">Cancel</Link>
            <button className="btn p" disabled={busy}>{busy ? "Saving..." : "Save product"}</button>
          </div>
        </header>
        {error && <p role="alert" className="m-0 rounded-lg bg-[#FFE4EB] p-3 text-sm">{error}</p>}

        <div className="flex flex-wrap items-start gap-6">
          <div className="flex min-w-0 flex-[999_1_520px] flex-col gap-6">
            <section className="card flex flex-col gap-4">
              <h2 className="h2">Details</h2>
              <div>
                <label className="lbl" htmlFor="t">Title</label>
                <input className="inp" id="t" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required />
              </div>
              <div>
                <label className="lbl" htmlFor="d">Description</label>
                <textarea className="inp" id="d" rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
              </div>
              <div className="max-w-[240px]">
                <label className="lbl" htmlFor="p">Price (PKR)</label>
                <input className="inp" id="p" onFocus={(e) => { const el = e.currentTarget; setTimeout(() => el.select(), 0); }} type="number" min={0} inputMode="numeric" value={form.price}
                  onChange={(e) => setForm({ ...form, price: Number(e.target.value) })} required />
              </div>
            </section>

            <section className="card flex flex-col gap-3">
              <div className="flex items-center justify-between"><h2 className="h2">Image</h2><span className="mut text-[13px]">JPG, PNG or WebP, up to 2 MB</span></div>
              <div className="flex flex-wrap items-center gap-3">
                <span className="flex h-[120px] w-[120px] items-center justify-center overflow-hidden rounded-lg bg-[#DFFCF3] text-[#5C6B70]">
                  <SafeImg src={form.image_url} />
                </span>
                <label className="flex h-[120px] w-[120px] cursor-pointer flex-col items-center justify-center gap-1.5 rounded-lg border border-dashed border-[#6B7B81] bg-white text-sm font-semibold focus-within:outline focus-within:outline-2 focus-within:outline-[#4D67A5]">
                  <Icon name="plus" size={24} /> {form.image_url ? "Replace" : "Add image"}
                  <input className="sr" type="file" accept="image/jpeg,image/png,image/webp"
                    onChange={async (e) => {
                      const f = e.target.files?.[0];
                      if (!f) return;
                      try { setForm({ ...form, image_url: await uploadImage(f) }); setError(""); } catch (err) { fail(err); }
                    }} />
                </label>
                <div className="min-w-[200px] flex-1">
                  <label className="lbl" htmlFor="iu">Or paste an image link</label>
                  <input className="inp" id="iu" placeholder="https://..." value={form.image_url} onChange={(e) => setForm({ ...form, image_url: e.target.value })} />
                </div>
              </div>
            </section>

            <section className="card flex flex-col gap-4">
              <div>
                <h2 className="h2">Variants and stock</h2>
                <p className="mut mb-0 mt-0.5 text-[13px]">One row for each size, unit or colour you sell. Each has its own stock count.</p>
              </div>
              <div className="overflow-x-auto">
                <table>
                  <thead><tr><th>SIZE / UNIT</th><th>COLOUR</th><th>STOCK</th><th /></tr></thead>
                  <tbody>
                    {form.variants.map((v, i) => (
                      <tr key={v.id ?? `new-${i}`}>
                        <td><label className="sr" htmlFor={`sz${i}`}>Size or unit, row {i + 1}</label><SizeSelect id={`sz${i}`} value={v.size} onChange={(size) => setVariant(i, { size })} /></td>
                        <td><label className="sr" htmlFor={`co${i}`}>Colour, row {i + 1}</label><input className="inp" id={`co${i}`} placeholder="e.g. Black" value={v.colour} onChange={(e) => setVariant(i, { colour: e.target.value })} style={{ minWidth: 100 }} /></td>
                        <td>
                          <label className="sr" htmlFor={`st${i}`}>Stock, row {i + 1}</label>
                          <input className="inp" id={`st${i}`} type="number" min={0} onFocus={(e) => { const el = e.currentTarget; setTimeout(() => el.select(), 0); }} value={v.stock} onChange={(e) => setVariant(i, { stock: Number(e.target.value) })} style={{ width: 96 }} />
                        </td>
                        <td className="whitespace-nowrap">
                          {(Number(v.stock) || 0) <= form.low_stock_level && <span className="chip mr-2" style={{ background: "#F44D78" }}>Running low</span>}
                          {form.variants.length > 1 && (
                            <button type="button" className="btn s" style={{ height: 36 }} aria-label={`Remove row ${i + 1}`}
                              onClick={() => setForm({ ...form, variants: form.variants.filter((_, n) => n !== i) })}>Remove</button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <button type="button" className="btn s" onClick={() => setForm({ ...form, variants: [...form.variants, { size: "", colour: "", stock: 0 }] })}>
                  <Icon name="plus" /> Add size or colour
                </button>
                <div className="mut text-sm">Total stock: <strong className="text-[#021F28]">{totalStock}</strong></div>
              </div>
            </section>
          </div>

          <aside className="flex min-w-0 max-w-full flex-[1_1_300px] flex-col gap-6">
            <section className="card flex flex-col gap-4">
              <h2 className="h2">Stock alert</h2>
              <div>
                <label className="lbl" htmlFor="th">Warn me at or below</label>
                <input className="inp" id="th" onFocus={(e) => { const el = e.currentTarget; setTimeout(() => el.select(), 0); }} type="number" min={0} style={{ width: 96 }} value={form.low_stock_level}
                  onChange={(e) => setForm({ ...form, low_stock_level: Number(e.target.value) })} />
                <div className="mut mt-1.5 text-[13px]">pieces, for any single variant</div>
              </div>
            </section>
            <section className="card flex flex-col gap-2" style={{ background: "#DFFCF3" }}>
              <h2 className="h2">What customers see</h2>
              <p className="m-0 text-[15px]">{form.title || "Your product"} · {money(Number(form.price) || 0)}</p>
              <p className="mut m-0 text-sm">{names.length ? `${names.join(", ")}. Sold-out options are hidden on the shop page.` : "Add sizes or colours so customers can ask about them."}</p>
            </section>
            {id && <button type="button" className="btn s" onClick={remove}>Delete product</button>}
          </aside>
        </div>
      </form>
    </Shell>
  );
}

export default function ProductEditPage() {
  return (
    <Suspense fallback={null}>
      <Editor />
    </Suspense>
  );
}
