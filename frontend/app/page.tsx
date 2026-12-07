import Link from "next/link";
import Icon from "@/components/Icon";

const bar = (label: string, pct: number, color: string, w = 84) => (
  <div className="flex items-center gap-2.5 text-[13px]">
    <span className="font-semibold" style={{ width: w }}>{label}</span>
    <div className="h-2 flex-1 rounded bg-[rgba(2,31,40,.1)]"><div className="bar h-2 rounded" style={{ width: `${pct}%`, background: color }} /></div>
  </div>
);

const steps = [
  ["1", "Share one link", "Get aiooms/business/your-shop the moment you sign up. Put it in your Instagram, Facebook and TikTok bios and ads. No website to build."],
  ["2", "Answer in one inbox", "Messages from your shop page, Facebook and Instagram land in one list, each linked to the product the customer asked about."],
  ["3", "Tap Add to order", "Turn a chat into an order with the customer, variant and price filled in. Stock goes down by itself and comes back if the order is cancelled."],
];

export default function Home() {
  return (
    <div className="app min-h-screen overflow-hidden">
      <div className="mx-auto max-w-[1200px] px-6 pt-4">
        <header className="gl sticky top-3 z-10 flex flex-wrap items-center justify-between gap-x-6 gap-y-3 rounded-full py-2.5 pl-7 pr-3">
          <span className="text-[21px] font-bold tracking-tight">AIOOMS</span>
          <nav aria-label="Page sections" className="hidden gap-7 text-[15px] font-medium md:flex">
            <a className="plain" href="#how">How it works</a>
            <a className="plain" href="#features">Features</a>
            <a className="plain" href="#pricing">Pricing</a>
          </nav>
          <div className="flex gap-2">
            <Link className="btn" href="/login" style={{ height: 40 }}>Log in</Link>
            <Link className="btn p" href="/register" style={{ height: 40 }}>Open your shop</Link>
          </div>
        </header>
      </div>

      <section className="mx-auto flex max-w-[980px] flex-col items-center gap-6 px-6 pb-12 pt-20 text-center md:pt-[88px]">
        <span className="chip" style={{ height: 30, padding: "0 16px", background: "#DFFCF3", boxShadow: "inset 0 0 0 1px rgba(2,31,40,.12)" }}>Made for local online stores and retailers</span>
        <h1 className="m-0 max-w-[900px] text-[40px] font-bold leading-[44px] tracking-[-.035em] [text-wrap:balance] md:text-[68px] md:leading-[72px]">Every chat. Every order. One calm place.</h1>
        <p className="mut m-0 max-w-[720px] text-lg leading-7 [text-wrap:pretty] md:text-[21px] md:leading-8">
          AIOOMS gives your shop a link, one inbox for Instagram, Facebook and your shop page, and orders and stock that update themselves.
        </p>
        <div className="mt-2 flex flex-wrap justify-center gap-3">
          <Link className="btn p" href="/register" style={{ height: 52, padding: "0 30px", fontSize: 17 }}>Open your shop</Link>
          <a className="btn s" href="#how" style={{ height: 52, padding: "0 30px", fontSize: 17 }}>See how it works</a>
        </div>
        <p className="mut m-0 text-sm">From PKR 500 a month. No website needed.</p>
      </section>

      <section aria-label="Product preview" className="mx-auto flex max-w-[1120px] flex-wrap items-center justify-center gap-6 px-6 py-6">
        <div className="flex flex-[0_1_270px] flex-col gap-6">
          <div className="hero float tile p-[22px]"><div className="text-[13px] opacity-80">Cash on delivery to collect</div><div className="my-1 text-[34px] font-bold tracking-tight">PKR 14,550</div><div className="text-[13px] opacity-80">3 orders out for delivery</div></div>
          <div className="gl float b tile p-5"><div className="mut text-[13px]">Your shop link</div><div className="mb-3 mt-1 break-all text-[17px] font-semibold">aiooms/business/sara</div><span className="chip" style={{ background: "#00B5B5" }}>Live</span></div>
        </div>
        <div className="gl float c flex max-w-[540px] flex-[1_1_440px] flex-col gap-4 p-6">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-full bg-[#021F28] font-semibold text-[#DFFCF3]">A</span>
              <div><div className="font-semibold">Ayesha Khan</div><span className="chip" style={{ height: 20, background: "#fff", boxShadow: "inset 0 0 0 1px rgba(2,31,40,.25)" }}>Instagram</span></div>
            </div>
            <span className="mut text-[13px]">Cotton kurta · PKR 3,200</span>
          </div>
          <div className="max-w-[82%] self-start bg-[#DFFCF3] px-4 py-3 text-[15px] leading-[22px]" style={{ borderRadius: "20px 20px 20px 6px" }}>Medium black available hai?</div>
          <div className="max-w-[82%] self-end px-4 py-3 text-[15px] leading-[22px] text-white" style={{ background: "linear-gradient(180deg,#5873B3,#4D67A5)", borderRadius: "20px 20px 6px 20px", boxShadow: "0 10px 20px -10px rgba(77,103,165,.8)" }}>Ji, 2 pieces bache hain. PKR 3,200.</div>
          <div className="max-w-[82%] self-start bg-[#DFFCF3] px-4 py-3 text-[15px] leading-[22px]" style={{ borderRadius: "20px 20px 20px 6px" }}>Mujhe 1 chahiye.</div>
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-[18px] bg-[rgba(2,31,40,.04)] py-3 pl-4 pr-3">
            <span className="text-sm">Stock for Medium / Black goes <strong>2 to 1</strong></span>
            <Link className="btn cta" href="/register" style={{ height: 40 }}><Icon name="plus" /> Add to order</Link>
          </div>
        </div>
        <div className="flex flex-[0_1_270px] flex-col gap-6">
          <div className="gl float b tile flex flex-col gap-3 p-5">
            <div className="font-semibold">Running low</div>
            <div className="flex items-center justify-between text-sm"><span>Cotton kurta<br /><span className="mut text-[13px]">Medium / Black</span></span><span className="chip" style={{ background: "#F44D78" }}>2 left</span></div>
          </div>
          <div className="gl float tile flex flex-col gap-3 p-5">
            <div className="font-semibold">Messages by channel</div>
            {bar("Instagram", 100, "#0181B3")}{bar("Facebook", 72, "#4D67A5")}{bar("Shop page", 48, "#00B5B5")}
          </div>
        </div>
      </section>
      <p className="mut mb-16 mt-0 text-center text-[13px]">Illustration with sample data</p>

      <section id="how" className="mx-auto flex max-w-[1120px] flex-col gap-10 px-6 py-14">
        <h2 className="reveal m-0 text-center text-[32px] font-bold leading-9 tracking-[-.03em] md:text-[44px] md:leading-[48px]">From shop link to order in three steps</h2>
        <div className="grid gap-6" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(300px,100%),1fr))" }}>
          {steps.map(([n, h, p]) => (
            <div key={n} className="card tile reveal !p-7">
              <span className="ico text-[17px] font-bold">{n}</span>
              <h3 className="mb-2 mt-5 text-[22px] font-semibold leading-7">{h}</h3>
              <p className="mut m-0 text-base leading-[25px]">{p}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="features" className="mx-auto flex max-w-[1120px] flex-col gap-10 px-6 py-14">
        <div className="reveal text-center">
          <h2 className="m-0 text-[32px] font-bold leading-9 tracking-[-.03em] md:text-[44px] md:leading-[48px]">Everything a local seller needs</h2>
          <p className="mut mb-0 mt-3 text-[19px]">Nothing you have to pay a developer for.</p>
        </div>
        <div className="flex flex-wrap gap-6">
          <div className="hero tile reveal flex min-h-[300px] flex-[2_1_560px] flex-col justify-between gap-6 p-9">
            <div>
              <h3 className="mb-2.5 mt-0 text-[30px] font-semibold leading-9 tracking-tight">One inbox for every channel</h3>
              <p className="m-0 max-w-[480px] text-[17px] leading-[26px] opacity-90">Instagram, Facebook and your shop page, side by side. Every chat is tagged with where it came from and which product it is about.</p>
            </div>
            <div className="flex flex-wrap gap-2">{["Instagram", "Facebook", "Shop page"].map((c) => <span key={c} className="chip glass" style={{ height: 30, padding: "0 14px", color: "#DFFCF3" }}>{c}</span>)}</div>
          </div>
          <div className="card tile reveal flex-[1_1_280px] !p-8" style={{ background: "#DFFCF3" }}>
            <span className="ico" style={{ background: "#fff" }}><Icon name="orders" size={22} /></span>
            <h3 className="mb-2 mt-5 text-2xl font-semibold leading-[30px]">Chat to order</h3>
            <p className="m-0 text-base leading-[25px]">Select a message, tap Add to order. The customer, product, variant and price are already filled in.</p>
          </div>
          <div className="card tile reveal flex-[1_1_300px] !p-8">
            <span className="ico"><Icon name="box" size={22} /></span>
            <h3 className="mb-2 mt-5 text-2xl font-semibold leading-[30px]">Inventory with variants</h3>
            <p className="mut mb-4 mt-0 text-base leading-[25px]">Every size and colour has its own stock count, with a warning before it runs out.</p>
            <div className="flex flex-wrap gap-2">
              <span className="chip" style={{ background: "#DFFCF3", boxShadow: "inset 0 0 0 1px rgba(2,31,40,.25)" }}>S / Black: 8</span>
              <span className="chip" style={{ background: "#F44D78" }}>M / Black: 2 left</span>
            </div>
          </div>
          <div className="card tile reveal flex-[1_1_300px] !p-8">
            <span className="ico"><Icon name="dashboard" size={22} /></span>
            <h3 className="mb-2 mt-5 text-2xl font-semibold leading-[30px]">Sales analytics</h3>
            <p className="mut mb-4 mt-0 text-base leading-[25px]">See which products and channels bring enquiries and which turn into orders.</p>
            <div className="flex flex-col gap-2.5">{bar("Enquiries", 100, "#0181B3")}{bar("Orders", 26, "#00B5B5")}</div>
          </div>
          <div className="card tile reveal flex-[1_1_300px] !p-8">
            <span className="ico"><Icon name="cart" size={22} /></span>
            <h3 className="mb-2 mt-5 text-2xl font-semibold leading-[30px]">Built for cash on delivery</h3>
            <p className="mut m-0 text-base leading-[25px]">A daily summary shows today&apos;s orders, the cash to collect and what is running low.</p>
          </div>
        </div>
      </section>

      <section id="pricing" className="mx-auto max-w-[1120px] px-6 py-14">
        <div className="gl reveal flex flex-wrap items-center justify-between gap-x-12 gap-y-8 p-8 md:p-12">
          <div className="flex-[1_1_320px]">
            <p className="mut m-0 text-[15px] font-semibold">PRICING</p>
            <div className="my-2 text-[44px] font-bold leading-[52px] tracking-[-.035em] md:text-[60px] md:leading-[64px]">PKR 500<span className="mut text-[22px] font-medium tracking-normal"> a month</span></div>
            <p className="mut m-0 text-[17px] leading-[26px]">Plans start here and stay affordable for sellers earning PKR 1 to 5 lakh a month.</p>
          </div>
          <ul className="m-0 flex flex-[1_1_300px] list-none flex-col gap-3.5 p-0 text-[17px]">
            <li>Your own shop link</li><li>One inbox for every channel</li><li>Orders, variants and automatic stock</li><li>Sales analytics and a daily summary</li>
          </ul>
          <Link className="btn p" href="/register" style={{ height: 52, padding: "0 30px", fontSize: 17 }}>Open your shop</Link>
        </div>
      </section>

      <section className="mx-auto max-w-[1120px] px-6 pb-[72px] pt-6">
        <div className="hero reveal flex flex-col items-center gap-6 px-8 py-[72px] text-center">
          <h2 className="m-0 max-w-[700px] text-[34px] font-bold leading-[40px] tracking-[-.03em] [text-wrap:balance] md:text-5xl md:leading-[52px]">Put the notebook down.</h2>
          <p className="m-0 max-w-[560px] text-[19px] leading-7 opacity-90">Open your shop, share the link, and let every chat turn into an order.</p>
          <Link className="btn cta" href="/register" style={{ height: 52, padding: "0 32px", fontSize: 17 }}>Open your shop</Link>
        </div>
      </section>
      <footer className="mut mx-auto max-w-[1120px] px-6 pb-10 text-center text-sm">AIOOMS, the All-In-One Order Management System</footer>
    </div>
  );
}
