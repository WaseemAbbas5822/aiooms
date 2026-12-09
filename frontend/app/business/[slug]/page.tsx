"use client";
import { Suspense, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import Icon from "@/components/Icon";
import SafeImg from "@/components/SafeImg";
import { API_URL, apiFetch } from "@/lib/api";
import { money } from "@/lib/ui";

type PublicProduct = {
  id: number;
  title: string;
  description: string;
  price: number;
  image_url: string;
  variants: { id: number; size: string; colour: string }[];
};
type Shop = { shop_name: string; shop_slug: string; products: PublicProduct[] };

function variantText(p: PublicProduct) {
  const uniq = (f: "size" | "colour") => [...new Set(p.variants.map((v) => v[f]).filter(Boolean))];
  const sizes = uniq("size");
  const colours = uniq("colour");
  return [sizes.join(", "), colours.length > 3 ? `${colours.length} colours` : colours.join(", ")].filter(Boolean).join(" · ") || "One size";
}

// A random id kept in this browser lets the customer read the seller's replies later.
function chatToken() {
  let t = localStorage.getItem("chat_token");
  if (!t) {
    t = crypto.randomUUID();
    localStorage.setItem("chat_token", t);
  }
  return t;
}

function ShopView() {
  const { slug } = useParams<{ slug: string }>();
  const [shop, setShop] = useState<Shop | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [productId, setProductId] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [contact, setContact] = useState("");
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState<{ ok: boolean; text: string } | null>(null);
  const [chat, setChat] = useState<{ direction: string; text: string }[]>([]);
  const [chatOpen, setChatOpen] = useState(false);
  const [followUp, setFollowUp] = useState("");
  const nameRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    apiFetch(`${API_URL}/shops/${slug}`)
      .then(async (res) => (res.ok ? setShop(await res.json()) : setNotFound(true)))
      .catch(() => setToast({ ok: false, text: "Could not reach the server." }));
  }, [slug]);

  useEffect(() => {
    const load = () =>
      apiFetch(`${API_URL}/shops/${slug}/chat/${chatToken()}`)
        .then((r) => (r.ok ? r.json() : []))
        .then(setChat)
        .catch(() => {});
    load();
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, [slug]);

  useEffect(() => {
    if (!toast?.ok) return;
    const t = setTimeout(() => setToast(null), 4500);
    return () => clearTimeout(t);
  }, [toast]);

  async function post(body: Record<string, unknown>) {
    return apiFetch(`${API_URL}/shops/${slug}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...body, chat_token: chatToken() }),
    });
  }

  async function send(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    const res = await post({ customer_name: name, customer_contact: contact, text, product_id: productId }).catch(() => null);
    setBusy(false);
    if (res?.ok) {
      localStorage.setItem("chat_name", name);
      setToast({ ok: true, text: "Message sent. Open My chat to see the seller's reply." });
      setText("");
    } else {
      setToast({ ok: false, text: res?.status === 429 ? "Too many messages. Please wait a minute." : "Could not send the message. Please try again." });
    }
  }

  async function sendFollowUp() {
    const t = followUp.trim();
    if (!t) return;
    const res = await post({ customer_name: localStorage.getItem("chat_name") || "Customer", text: t }).catch(() => null);
    if (res?.ok) {
      setFollowUp("");
      setChat([...chat, { direction: "in", text: t }]);
    }
  }

  if (notFound)
    return (
      <div className="app flex min-h-screen flex-col items-center justify-center gap-3 p-6 text-center">
        <span className="ico"><Icon name="box" size={22} /></span>
        <h1 className="m-0 text-2xl font-bold">Shop not found</h1>
        <p className="mut m-0">This link may be wrong, or the shop is closed.</p>
      </div>
    );
  if (!shop) return <div className="app min-h-screen p-8"><p className="mut">Loading shop...</p></div>;

  const asked = shop.products.find((p) => p.id === productId);

  return (
    <div className="app min-h-screen">
      <nav className="sticky top-0 z-10 border-b border-[rgba(2,31,40,.14)] bg-[rgba(255,255,255,.88)] backdrop-blur"><div className="mx-auto flex max-w-[1100px] items-center justify-between gap-3 px-4 py-3 sm:px-8"><a href="#top" className="flex items-center gap-2.5 no-underline" style={{ color: "inherit" }}><span className="ico"><Icon name="box" size={18} /></span><span className="text-[18px] font-bold">{shop.shop_name}</span></a><div className="flex items-center gap-2"><a className="btn s" href="#products">Products</a><a className="btn s" href="#ask">Ask the seller</a></div></div></nav><div id="top" className="mx-auto flex max-w-[1100px] flex-col gap-6 px-4 pb-10 pt-8 sm:px-8">
        <header className="flex flex-col gap-2 border-b border-[rgba(2,31,40,.14)] pb-4">
          
          <h1 className="m-0 text-[32px] font-bold leading-[38px]">{shop.shop_name}</h1>
          <p className="m-0 text-base leading-6">Browse the products and ask the seller directly. Cash on delivery.</p>
        </header>

        <section id="products" aria-label="Products" className="grid gap-x-4 gap-y-5" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(230px,100%),1fr))" }}>
          {shop.products.length === 0 && <p className="mut col-span-full m-0">No products yet. Please check back soon.</p>}
          {shop.products.map((p) => {
            const soldOut = p.variants.length === 0;
            return (
              <div key={p.id} className="tile flex flex-col gap-2">
                <div className="flex aspect-square items-center justify-center overflow-hidden rounded-[22px] text-[#5C6B70]"
                  style={{ background: "linear-gradient(145deg,#F2FFFB,#DFFCF3 55%,#C6F2E6)", boxShadow: "inset 0 1px 0 #fff,0 14px 28px -16px rgba(2,31,40,.3)", opacity: soldOut ? 0.6 : 1 }}>
                  <SafeImg src={p.image_url} size={32} />
                </div>
                <div>
                  <div className="text-[15px] font-semibold">{p.title}</div>
                  <div className="mt-0.5 text-[15px]">{money(p.price)}</div>
                  <div className="mut mt-0.5 text-[13px]">{soldOut ? "Back soon" : variantText(p)}</div>
                </div>
                {soldOut ? (
                  <span className="btn s" style={{ width: "100%", color: "#5C6B70", boxShadow: "inset 0 0 0 1px rgba(2,31,40,.14)", cursor: "default" }}>Sold out</span>
                ) : (
                  <a className="btn s" href="#ask" style={{ width: "100%" }}
                    onClick={() => { setProductId(p.id); setTimeout(() => nameRef.current?.focus(), 400); }}>
                    Ask about this
                  </a>
                )}
              </div>
            );
          })}
        </section>

        <form id="ask" onSubmit={send} className="card flex w-full max-w-[560px] flex-col gap-3.5" style={{ background: "#DFFCF3" }}>
          <div>
            <h2 className="h2">{asked ? `Ask ${shop.shop_name} about ${asked.title}` : `Ask ${shop.shop_name} a question`}</h2>
            <p className="mut mb-0 mt-0.5 text-sm">The seller replies here. Tap My chat to read the answer.</p>
          </div>
          {asked && (
            <button type="button" className="btn s self-start" style={{ height: 32, fontSize: 13 }} onClick={() => setProductId(null)}>Not about this product</button>
          )}
          <div><label className="lbl" htmlFor="cn">Your name</label><input ref={nameRef} className="inp" id="cn" autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} required /></div>
          <div><label className="lbl" htmlFor="cp">Phone or email (optional)</label><input className="inp" id="cp" autoComplete="tel" placeholder="03XX XXXXXXX" value={contact} onChange={(e) => setContact(e.target.value)} /></div>
          <div><label className="lbl" htmlFor="cm">Message</label><textarea className="inp" id="cm" rows={3} style={{ resize: "none" }} placeholder="Is medium available in black?" value={text} onChange={(e) => setText(e.target.value)} required /></div>
          <button className="btn p" style={{ height: 48 }} disabled={busy}><Icon name="chat" /> {busy ? "Sending..." : "Send message"}</button>
        </form>

        <footer className="mut text-center text-[13px]">Shop powered by AIOOMS</footer>
      </div>

      {chat.length > 0 && (
        <div className="fixed bottom-4 right-4 z-40 w-[calc(100%-2rem)] max-w-sm">
          {chatOpen && (
            <div className="gl mb-2 overflow-hidden">
              <div className="flex max-h-72 flex-col gap-2 overflow-y-auto p-3" role="log" aria-label="Your conversation">
                {chat.map((m, i) => (
                  <p key={i} className="m-0 max-w-[82%] px-3.5 py-2.5 text-[15px] leading-[22px]"
                    style={m.direction === "in"
                      ? { alignSelf: "flex-end", background: "linear-gradient(180deg,#5873B3,#4D67A5)", color: "#fff", borderRadius: "20px 20px 6px 20px" }
                      : { alignSelf: "flex-start", background: "#DFFCF3", borderRadius: "20px 20px 20px 6px" }}>
                    {m.text}
                  </p>
                ))}
              </div>
              <div className="flex gap-2 border-t border-[rgba(2,31,40,.14)] p-2">
                <label className="sr" htmlFor="fu">Write a message</label>
                <input className="inp" id="fu" style={{ height: 40 }} placeholder="Write a message..." value={followUp}
                  onChange={(e) => setFollowUp(e.target.value)} onKeyDown={(e) => e.key === "Enter" && sendFollowUp()} />
                <button type="button" className="btn p" style={{ height: 40 }} onClick={sendFollowUp}>Send</button>
              </div>
            </div>
          )}
          <div className="flex justify-end">
            <button type="button" className="btn p" aria-expanded={chatOpen} onClick={() => setChatOpen(!chatOpen)}>
              <Icon name="chat" /> My chat{chat[chat.length - 1].direction === "out" ? " (new reply)" : ""}
            </button>
          </div>
        </div>
      )}

      {toast && (
        <div role="status" className="fixed bottom-20 left-1/2 z-50 -translate-x-1/2 rounded-full px-6 py-3 text-sm font-semibold shadow-xl"
          style={{ background: toast.ok ? "#00B5B5" : "#F44D78", color: "#021F28" }}>
          {toast.text}
        </div>
      )}
    </div>
  );
}

export default function ShopPage() {
  return (
    <Suspense fallback={<div className="app min-h-screen p-8"><p className="mut">Loading shop...</p></div>}>
      <ShopView />
    </Suspense>
  );
}
