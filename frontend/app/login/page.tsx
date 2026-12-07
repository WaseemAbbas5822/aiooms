"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import AuthShell from "@/components/AuthShell";
import { loginVendor } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await loginVendor(email, password);
      router.push("/dashboard");
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  return (
    <AuthShell mode="login" title="Welcome back" subtitle="Log in to see today's messages and orders.">
      <form onSubmit={onSubmit} className="flex flex-col gap-4">
        <div>
          <label className="lbl" htmlFor="le">Email</label>
          <input className="inp" id="le" type="email" autoComplete="email" value={email}
            onChange={(e) => setEmail(e.target.value)} required />
        </div>
        <div>
          <label className="lbl" htmlFor="lp">Password</label>
          <input className="inp" id="lp" type="password" autoComplete="current-password" value={password}
            onChange={(e) => setPassword(e.target.value)} required />
        </div>
        {error && <p role="alert" className="m-0 rounded-lg bg-[#FFE4EB] p-3 text-sm">{error}</p>}
        <button disabled={busy} className="btn p" style={{ height: 48 }}>{busy ? "Logging in..." : "Log in"}</button>
      </form>
    </AuthShell>
  );
}
