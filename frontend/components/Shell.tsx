"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import Icon from "@/components/Icon";
import { getDashboardSummary, getMe } from "@/lib/api";

const nav = [
  { href: "/dashboard", label: "Dashboard", icon: "dashboard" },
  { href: "/products", label: "Products", icon: "box" },
  { href: "/inbox", label: "Inbox", icon: "chat" },
  { href: "/orders", label: "Orders", icon: "orders" },
  { href: "/settings", label: "Settings", icon: "settings" },
] as const;

export default function Shell({
  title,
  subtitle,
  flush,
  children,
}: {
  title?: string;
  subtitle?: string;
  flush?: boolean; // the Inbox fills the page edge to edge
  children: React.ReactNode;
}) {
  const path = usePathname();
  const router = useRouter();
  const [me, setMe] = useState<{ shop_name: string; shop_slug: string } | null>(null);
  const [waiting, setWaiting] = useState(0);

  useEffect(() => {
    getMe().then(setMe).catch(() => {});
    getDashboardSummary().then((d) => setWaiting(d.totals.waiting_chats)).catch(() => {});
  }, []);

  function logout() {
    localStorage.removeItem("token");
    router.replace("/login");
  }

  return (
    <div className="app flex min-h-screen flex-wrap items-stretch">
      {/* desktop: pinned to the screen as one piece; only the page content scrolls */}
      <nav aria-label="Main" className="side flex flex-[0_0_232px] flex-col gap-6 px-3.5 py-6 text-[#DFFCF3] max-md:m-2 max-md:flex-[1_1_100%] md:sticky md:top-3 md:h-[calc(100vh-24px)] md:self-start md:overflow-y-auto">
        <div className="px-3 text-[22px] font-bold tracking-tight">AIOOMS</div>
        <div className="glass px-3.5 py-3" style={{ borderRadius: 16 }}>
          <div className="text-[15px] font-semibold">{me?.shop_name ?? "Your shop"}</div>
          <div className="mt-1 truncate text-[13px] text-[#A1A1A1]">{me ? `aiooms/business/${me.shop_slug}` : " "}</div>
        </div>
        <div className="flex flex-col gap-1">
          {nav.map((n) => {
            const on = path.startsWith(n.href);
            return (
              <Link key={n.href} href={n.href} className={`ni${on ? " on" : ""}`} aria-current={on ? "page" : undefined}>
                <Icon name={n.icon} />
                {n.label}
                {n.href === "/inbox" && waiting > 0 && (
                  <span className="chip ml-auto" style={{ height: 20, padding: "0 7px", background: "#F44D78" }}>{waiting}</span>
                )}
              </Link>
            );
          })}
        </div>
        <div className="mt-auto flex flex-col gap-1">
          {me && (
            <a className="ni" href={`/business/${me.shop_slug}`}>
              <Icon name="external" />View my shop
            </a>
          )}
          <button className="ni" type="button" onClick={logout}>
            <Icon name="logout" />Log out
          </button>
        </div>
      </nav>

      <main className={`flex min-w-0 flex-[999_1_560px] flex-col gap-6 ${flush ? "p-3" : "p-5 md:px-10 md:py-8"}`}>
        {title && (
          <header>
            <h1 className="m-0 text-[28px] font-bold leading-[34px]">{title}</h1>
            {subtitle && <p className="mut mb-0 mt-1 text-[15px]">{subtitle}</p>}
          </header>
        )}
        {children}
      </main>
    </div>
  );
}
