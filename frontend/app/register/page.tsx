"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import AuthShell from "@/components/AuthShell";
import { registerVendor } from "@/lib/api";

const slugOf = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "your-shop";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({ name: "", email: "", password: "", shop_name: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [caution, setCaution] = useState("");

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const res = await registerVendor(form);
      if (res.warning) return setCaution(res.warning); // let the seller read their real link before moving on
      router.push("/dashboard");
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  return (
    <AuthShell mode="register" title="Open your shop" subtitle="Your shop link is ready the moment you sign up.">
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <div>
          <label className="lbl" htmlFor="rn">Your name</label>
          <input className="inp" id="rn" autoComplete="name" value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })} required />
        </div>
        <div>
          <label className="lbl" htmlFor="re">Email</label>
          <input className="inp" id="re" type="email" autoComplete="email" value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })} required />
        </div>
        <div>
          <label className="lbl" htmlFor="rp">Password</label>
          <input className="inp" id="rp" type="password" autoComplete="new-password" minLength={8} value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })} required />
          <div className="mut mt-1.5 text-[13px]">At least 8 characters.</div>
        </div>
        <div>
          <label className="lbl" htmlFor="rs">Shop name</label>
          <input className="inp" id="rs" placeholder="e.g. Sara Collection" value={form.shop_name}
            onChange={(e) => setForm({ ...form, shop_name: e.target.value })} required />
        </div>
        <div className="rounded-lg bg-[#DFFCF3] px-4 py-3 text-sm">
          <span className="mut">Your shop link</span>
          <div className="mt-0.5 break-all text-base font-semibold">aiooms/business/{slugOf(form.shop_name)}</div>
        </div>
        {error && <p role="alert" className="m-0 rounded-lg bg-[#FFE4EB] p-3 text-sm">{error}</p>}
        {caution ? (
          <>
            <p role="status" className="m-0 rounded-lg bg-[#FFF4D6] p-3 text-sm"><strong>Shop created.</strong> {caution}</p>
            <Link href="/dashboard" className="btn p" style={{ height: 48 }}>Continue to my dashboard</Link>
          </>
        ) : (
          <button disabled={busy} className="btn p" style={{ height: 48 }}>{busy ? "Creating..." : "Create my shop"}</button>
        )}
      </form>
    </AuthShell>
  );
}
