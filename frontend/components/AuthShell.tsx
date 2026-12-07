import Link from "next/link";

// Sign-in and register share one screen with a toggle, as in the design.
export default function AuthShell({
  mode,
  title,
  subtitle,
  children,
}: {
  mode: "register" | "login";
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  const tab = (on: boolean) =>
    `flex h-11 flex-1 items-center justify-center rounded-full text-[15px] font-semibold no-underline transition-colors ${
      on ? "bg-[#4D67A5] !text-white" : "text-[#021F28]"
    }`;
  return (
    <div className="app flex min-h-screen flex-wrap items-stretch">
      <section className="hero m-3 flex min-w-0 flex-[1_1_420px] flex-col justify-between gap-8 px-8 py-10 md:px-14 md:py-[52px]">
        <Link href="/" className="text-[26px] font-bold tracking-tight !text-[#DFFCF3] no-underline">AIOOMS</Link>
        <div className="max-w-[460px]">
          <p className="m-0 mb-4 text-[13px] font-semibold tracking-[.04em] text-[#55ADEF]">FOR LOCAL ONLINE STORES AND RETAILERS</p>
          <h2 className="m-0 text-[34px] font-bold leading-[40px] tracking-tight md:text-[44px] md:leading-[48px]">One shop link. One inbox. No notebook.</h2>
          <p className="mb-0 mt-5 text-[17px] leading-[26px] text-[#A1A1A1]">
            Share your link on Instagram, Facebook and TikTok, answer every customer in one place, and turn a chat into an order with one tap.
          </p>
        </div>
        <div className="glass float relative max-w-[380px] px-[22px] py-5">
          <div className="text-[13px] opacity-80">New order from chat</div>
          <div className="my-1 text-[18px] font-semibold">Ayesha Khan · Cotton kurta</div>
          <div className="text-[14px] opacity-90">Medium / Black · PKR 3,200 · cash on delivery</div>
          <div className="mt-3"><span className="chip" style={{ background: "#F44D78" }}>Stock 2 to 1</span></div>
        </div>
      </section>

      <section className="flex min-w-0 flex-[1_1_480px] items-center justify-center px-6 py-10">
        <div className="gl flex w-full max-w-[440px] flex-col gap-6 p-8">
          <div className="flex overflow-hidden rounded-full" style={{ boxShadow: "inset 0 0 0 1px #6B7B81" }}>
            <Link href="/register" className={tab(mode === "register")} aria-current={mode === "register" ? "page" : undefined}>Create shop</Link>
            <Link href="/login" className={tab(mode === "login")} aria-current={mode === "login" ? "page" : undefined}>Log in</Link>
          </div>
          <div>
            <h1 className="m-0 text-[28px] font-bold leading-[34px]">{title}</h1>
            <p className="mut mb-0 mt-1.5 text-[15px]">{subtitle}</p>
          </div>
          {children}
        </div>
      </section>
    </div>
  );
}
