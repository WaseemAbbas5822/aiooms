"use client";
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import Shell from "@/components/Shell";

const plans = [
  { id: "free", name: "Free", price: "PKR 0", note: "For new, small vendors",
    features: ["Up to 20 products", "Shop link and chat orders", "Dashboard and stock alerts"] },
  { id: "standard", name: "Standard", price: "PKR 500 - 1,000 / month", note: "For growing vendors",
    features: ["Unlimited products", "Facebook and Instagram inbox", "Everything in Free"] },
  { id: "premium", name: "Premium", price: "Coming soon", note: "AI sales agent",
    features: ["Replies to customers for you", "Monthly usage limit", "Everything in Standard"] },
];

function Plans() {
  const router = useRouter();
  const reason = useSearchParams().get("reason");
  const [asked, setAsked] = useState(false);

  useEffect(() => {
    if (!localStorage.getItem("token")) router.replace("/login");
  }, [router]);

  return (
    <Shell title="Plans" subtitle="Pick the plan that fits your shop">
      <div className="flex flex-col gap-6">
        {reason === "limit" && (
          <p role="status" className="m-0 rounded-lg bg-[#FFE4EB] p-3 text-sm">
            You have reached the Free plan limit of 20 products. Upgrade to add more.
          </p>
        )}
        {asked && (
          <p role="status" className="m-0 rounded-lg bg-[#DFFCF3] p-3 text-sm">
            Thanks! The AIOOMS team will contact you with payment details (JazzCash / Easypaisa) and activate your plan.
          </p>
        )}
        <div className="grid gap-4 md:grid-cols-3">
          {plans.map((p) => (
            <section key={p.id} className="flex flex-col gap-3 rounded-2xl bg-white p-6 shadow-sm">
              <h2 className="m-0 text-xl font-bold">{p.name}</h2>
              <p className="m-0 text-2xl font-bold">{p.price}</p>
              <p className="m-0 text-sm opacity-70">{p.note}</p>
              <ul className="m-0 flex flex-col gap-1 pl-5 text-sm">
                {p.features.map((f) => <li key={f}>{f}</li>)}
              </ul>
              {p.id === "free" && <button className="btn s mt-auto" disabled>Your current plan</button>}
              {p.id === "standard" && <button className="btn p mt-auto" onClick={() => setAsked(true)}>Upgrade</button>}
              {p.id === "premium" && <button className="btn s mt-auto" disabled>Coming soon</button>}
            </section>
          ))}
        </div>
        <Link href="/products" className="btn s w-fit">Back to products</Link>
      </div>
    </Shell>
  );
}

export default function PricingPage() {
  return <Suspense><Plans /></Suspense>;
}