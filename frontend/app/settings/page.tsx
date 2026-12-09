"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Shell from "@/components/Shell";
import Icon from "@/components/Icon";
import { changePassword, connectFacebook, getMe, importProducts, updateProfile } from "@/lib/api";

type Me = { name: string; email: string; shop_name: string; shop_slug: string };

export default function SettingsPage() {
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [profile, setProfile] = useState({ name: "", shop_name: "" });
  const [pw, setPw] = useState({ current: "", next: "" });
  const [csvCautions, setCsvCautions] = useState<string[]>([]);
  const [fb, setFb] = useState({ page_id: "", token: "" });
  const [msg, setMsg] = useState<Record<string, { ok: boolean; text: string }>>({});
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!localStorage.getItem("token")) {
      router.replace("/login");
      return;
    }
    getMe()
      .then((m: Me) => { setMe(m); setProfile({ name: m.name, shop_name: m.shop_name }); })
      .catch(() => router.replace("/login"));
  }, [router]);

  // runs one action and shows its result under that card
  async function run(card: string, ok: string, fn: () => Promise<unknown>) {
    try {
      await fn();
      setMsg((m) => ({ ...m, [card]: { ok: true, text: ok } }));
      return true;
    } catch (err) {
      const text = (err as Error).message;
      if (text === "UNAUTHORIZED") router.replace("/login");
      setMsg((m) => ({ ...m, [card]: { ok: false, text } }));
      return false;
    }
  }
  const note = (card: string) =>
    msg[card] && (
      <p role="status" className="m-0 rounded-lg p-3 text-sm" style={{ background: msg[card].ok ? "#DFFCF3" : "#FFE4EB" }}>{msg[card].text}</p>
    );

  const [slugEdit, setSlugEdit] = useState<string | null>(null);
  if (!me) return <Shell title="Settings"><p className="mut">Loading...</p></Shell>;
  const url = `${window.location.origin}/business/${me.shop_slug}`;

  return (
    <Shell title="Settings" subtitle="Your shop, channels and account">
      <div className="grid items-start gap-6" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(420px,100%),1fr))" }}>
        <form className="card flex flex-col gap-4" onSubmit={async (e) => {
          e.preventDefault();
          if (await run("shop", "Saved.", () => updateProfile(profile.name, profile.shop_name, slugEdit ?? undefined))) getMe().then(setMe).catch(() => {});
        }}>
          <h2 className="h2">Shop</h2>
          <div>
            <label className="lbl" htmlFor="sn">Shop name</label>
            <input className="inp" id="sn" value={profile.shop_name} onChange={(e) => setProfile({ ...profile, shop_name: e.target.value })} required />
          </div>
          <div>
            <div className="lbl">Shop link</div>
            <div className="flex items-center overflow-hidden rounded border border-[#6B7B81]">
              <span className="mut flex h-[42px] items-center whitespace-nowrap bg-[#DFFCF3] px-3 text-[15px]">aiooms/business/</span>
              <input className="h-[42px] min-w-0 flex-1 bg-white px-3 text-[15px] outline-none !border-0 !rounded-none !shadow-none" aria-label="Shop link" maxLength={60} value={slugEdit ?? me.shop_slug} onChange={(e) => setSlugEdit(e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, "-"))} />
            </div>
            <div className="mut mt-1.5 text-[13px]">Use this link in your Instagram, Facebook and TikTok bios and ads. It does not change when you rename the shop. Edit the link above to change it, but the old link will stop working.</div>
          </div>
          {note("shop")}
          <div className="flex flex-wrap gap-3">
            <button className="btn p">Save shop</button>
            <button type="button" className="btn s" onClick={() => { navigator.clipboard.writeText(url); setCopied(true); setTimeout(() => setCopied(false), 1800); }}>
              {copied ? "Copied" : "Copy link"}
            </button>
            <a className="btn s" href={`/business/${me.shop_slug}`}><Icon name="external" /> Preview shop</a>
          </div>
        </form>

        <section className="card flex flex-col gap-4">
          <h2 className="h2">Channels</h2>
          <div className="flex items-center justify-between gap-3 border-b border-[rgba(2,31,40,.08)] pb-3">
            <div><div className="font-semibold">Shop page</div><div className="mut text-[13px]">Messages from your shop link</div></div>
            <span className="chip" style={{ background: "#00B5B5" }}>Live</span>
          </div>
          <div className="flex items-center justify-between gap-3 border-b border-[rgba(2,31,40,.08)] pb-3">
            <div><div className="font-semibold">Instagram</div><div className="mut text-[13px]">Demo channel with simulated messages</div></div>
            <span className="chip" style={{ background: "#DFFCF3", border: "1px solid #6B7B81" }}>Demo</span>
          </div>
          <form className="flex flex-col gap-3" onSubmit={async (e) => {
            e.preventDefault();
            if (await run("fb", "Connected. New Messenger messages will appear in your inbox.", () => connectFacebook(fb.page_id.trim(), fb.token.trim())))
              setFb({ page_id: "", token: "" });
          }}>
            <div><div className="font-semibold">Facebook Messenger</div><div className="mut text-[13px]">Connect your Page to receive and answer messages.</div></div>
            <div><label className="lbl" htmlFor="fp">Page ID</label><input className="inp" id="fp" autoComplete="off" inputMode="numeric" pattern="[0-9]+" title="Page ID is a number, found in your Facebook Page settings" placeholder="e.g. 123456789012345" value={fb.page_id} onChange={(e) => setFb({ ...fb, page_id: e.target.value })} required /></div>
            <div><label className="lbl" htmlFor="ft">Page access token</label><input className="inp" id="ft" type="password" autoComplete="new-password" value={fb.token} onChange={(e) => setFb({ ...fb, token: e.target.value })} required /></div>
            {note("fb")}
            <button className="btn s self-start">Connect Page</button>
          </form>
        </section>

        <section className="card flex flex-col gap-4">
          <div>
            <h2 className="h2">Import products</h2>
            <p className="mut mb-0 mt-0.5 text-[13px]">
              Upload a CSV with the columns <code>title, price, size, colour, stock</code>. One row per size or colour; rows with the same title become one product.
            </p>
          </div>
          <div>
            <label className="lbl" htmlFor="csv">CSV file</label>
            <input id="csv" type="file" accept=".csv,text/csv" className="text-sm"
              onChange={async (e) => {
                const f = e.target.files?.[0];
                if (!f) return;
                let n = 0;
                setCsvCautions([]);
                await run("csv", "", async () => {
                  const r = await importProducts(f);
                  n = r.imported;
                  setCsvCautions(r.warnings);
                });
                setMsg((m) => (m.csv?.ok ? { ...m, csv: { ok: true, text: `Imported ${n} product(s). See them under Products.` } } : m));
                e.target.value = "";
              }} />
          </div>
          {note("csv")}
          {csvCautions.length > 0 && (
            <div role="status" className="rounded-lg bg-[#FFF4D6] p-3 text-sm">
              <strong>Please check:</strong>
              <ul className="m-0 mt-1 list-disc pl-5">{csvCautions.map((w) => <li key={w}>{w}</li>)}</ul>
            </div>
          )}
          <Link href="/products" className="text-sm font-semibold !text-[#4D67A5]">Go to Products</Link>
        </section>

        <section className="card flex flex-col gap-4">
          <h2 className="h2">Account</h2>
          <form className="flex flex-col gap-4" onSubmit={async (e) => {
            e.preventDefault();
            await run("name", "Saved.", () => updateProfile(profile.name, profile.shop_name));
          }}>
            <div><label className="lbl" htmlFor="an">Your name</label><input className="inp" id="an" value={profile.name} onChange={(e) => setProfile({ ...profile, name: e.target.value })} required /></div>
            <div><label className="lbl" htmlFor="ae">Email</label><input className="inp" id="ae" value={me.email} readOnly aria-readonly="true" /></div>
            {note("name")}
            <button className="btn s self-start">Save name</button>
          </form>
          <form className="flex flex-col gap-4 border-t border-[rgba(2,31,40,.08)] pt-4" onSubmit={async (e) => {
            e.preventDefault();
            if (await run("pw", "Password changed.", () => changePassword(pw.current, pw.next))) setPw({ current: "", next: "" });
          }}>
            <div><label className="lbl" htmlFor="cp">Current password</label><input className="inp" id="cp" type="password" autoComplete="current-password" value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} required /></div>
            <div>
              <label className="lbl" htmlFor="np">New password</label>
              <input className="inp" id="np" type="password" autoComplete="new-password" minLength={8} value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} required />
              <div className="mut mt-1.5 text-[13px]">At least 8 characters.</div>
            </div>
            {note("pw")}
            <button className="btn s self-start">Change password</button>
          </form>
        </section>
      </div>
    </Shell>
  );
}
