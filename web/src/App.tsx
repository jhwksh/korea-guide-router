// 전에 만든 jhwlab-chatbot 화면을 가져와 새 라우터 서버(/api/ask)에 연결했습니다. 키는 서버에만 있습니다.
import { useEffect, useRef, useState } from "react";

type Reply = {
  route: string; route_label: string; confidence: number; reason: string; handoff: boolean;
  answer: string; korean: string; romanization: string; from_blog: boolean; check_official: boolean;
  sources: { title: string; url: string; image: string; checked: string }[]; buttons: string[];
};
type Turn = { id: number; question: string; reply?: Reply; error?: string; stopped?: boolean; thumb?: "up" | "down" };

const SAMPLES: [string, string][] = [
  ["🥣 Why red bean porridge?", "Why do Koreans eat red bean porridge in winter?"],
  ["🗼 Namsan Tower in February", "Is Namsan Tower open in February 2027?"],
  ["🍖 Korean BBQ alone?", "Can I eat Korean BBQ alone?"],
  ["💳 T-money or WOWPASS?", "T-money or WOWPASS?"],
];
const BANNER = "https://blogger.googleusercontent.com/img/b/R29vZ2xl/AVvXsEgbK-sPZXTFPsaF8D_UJjaMTIX1ZSJOnthlx_TlQFuZe6jQARlVDiUBZAi2NYf8spmu7Mo6e9IKwqi0ZIriuamcV6o96PuZQfbouqqm0WyktkA2jIrzyqQpQpX5Vey4y-ku_d2CNtAB_lirIPqboOKzpMBI4rk-PT-z6r4vZqAz9ydtg1Mq-WLR-9QInTs/w1000/SE-f3e53519-0b6d-4759-af3b-e329bb3f42ae.jpg";

export default function App() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const abort = useRef<AbortController | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => { if (turns.length) endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [turns]);

  const patch = (id: number, p: Partial<Turn>) => setTurns(ts => ts.map(t => (t.id === id ? { ...t, ...p } : t)));

  const ask = async (text: string) => {
    const question = text.trim();
    if (!question || busy) return;
    const id = Date.now();
    setTurns(ts => [...ts, { id, question }]);
    setQ(""); setBusy(true);
    const ctl = new AbortController(); abort.current = ctl;
    try {
      const res = await fetch("/api/ask", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question }), signal: ctl.signal,
      });
      const body = await res.json().catch(() => null);
      if (!res.ok || !body) patch(id, { error: typeof body?.detail === "string" ? body.detail : "Something went wrong. Please try again." });
      else patch(id, { reply: body });
    } catch (e: any) {
      patch(id, e.name === "AbortError" ? { stopped: true } : { error: "Could not reach the guide. Please try again." });
    }
    setBusy(false);
  };

  // 사람 피드백은 이 브라우저에만 저장합니다.
  const rate = (t: Turn, thumb: "up" | "down") => {
    patch(t.id, { thumb });
    try {
      const all = JSON.parse(localStorage.getItem("guide-feedback") || "{}");
      all[t.id] = { question: t.question, route: t.reply?.route, answer: t.reply?.answer, thumb };
      localStorage.setItem("guide-feedback", JSON.stringify(all));
    } catch { /* 저장 불가여도 화면에는 반영 */ }
  };

  return (
    <div className="app">
      <header className="top">
        <div className="banner-img" style={{ backgroundImage: `url(${BANNER})` }} />
        <div className="welcome">
          <h1>Ask me anything about Korea</h1>
          <p className="lead">Culture, places, food and getting around, with tips from the <a href="https://www.jhwlab.com" target="_blank" rel="noreferrer">JHW Lab</a> travel guides.</p>
        </div>
      </header>

      <main className="chat">
        {turns.length === 0 && (
          <div className="empty">
            <div className="bubble bot">Hi! 👋 I'm your Korean friend. Ask me about culture, sights, food, shopping or getting around.</div>
            <div className="samples">
              {SAMPLES.map(([label, s]) => <button key={s} className="chip" onClick={() => ask(s)} disabled={busy}>{label}</button>)}
            </div>
          </div>
        )}

        {turns.map(t => {
          const r = t.reply;
          const photo = r?.sources.find(s => s.image);
          return (
            <div key={t.id} className="turn">
              <div className="bubble me">{t.question}</div>
              <div className={r?.handoff ? "bubble bot handoff" : "bubble bot"}>
                {!r && !t.error && !t.stopped && <span className="typing">Finding the answer…</span>}
                {t.stopped && <span className="typing">(stopped)</span>}
                {t.error && <div className="banner">{t.error}<div className="row"><button onClick={() => ask(t.question)} disabled={busy}>Try again</button></div></div>}
                {r && <>
                  {r.handoff && <p className="handoff-title">📞 Please ask a specialist</p>}
                  <p className="a">{r.answer}</p>
                  {r.korean && <p className="korean"><b lang="ko">{r.korean}</b><span>{r.romanization}</span></p>}
                  {!r.handoff && !r.from_blog && <p className="note">General tip, not checked against a source. Please confirm before you go.</p>}
                  {r.check_official && <p className="note">Dates and prices can change. Please check the official site.</p>}
                  {photo && (
                    <div className="photos">
                      <a className="photo" href={photo.url} target="_blank" rel="noreferrer">
                        <img src={photo.image} alt="" loading="lazy" onError={e => { (e.currentTarget.parentElement as HTMLElement).style.display = "none"; }} />
                      </a>
                    </div>
                  )}
                  {r.sources.length > 0 && (
                    <div className="sources">
                      {r.sources.map(s => <a key={s.url} className="src" href={s.url} target="_blank" rel="noreferrer">{s.checked ? `✅ Official: ${s.title}, checked ${s.checked}` : `📄 ${s.title}`}</a>)}
                    </div>
                  )}
                  {r.buttons.length > 0 && (
                    <div className="samples">
                      {r.buttons.map(b => <button key={b} className="chip next" onClick={() => ask(b)} disabled={busy}>{b}</button>)}
                    </div>
                  )}
                  <p className="route" title={r.reason}>
                    <span>분야 <b>{r.route_label}</b></span>
                    <span>확신도 <b>{Math.round(r.confidence * 100)}%</b></span>
                    <span>넘기기 <b>{r.handoff ? "넘김" : "아니오"}</b></span>
                  </p>
                  <div className="after">
                    <button className={t.thumb === "up" ? "mini on" : "mini"} onClick={() => rate(t, "up")} aria-label="Helpful">👍</button>
                    <button className={t.thumb === "down" ? "mini on" : "mini"} onClick={() => rate(t, "down")} aria-label="Not helpful">👎</button>
                  </div>
                </>}
              </div>
            </div>
          );
        })}
        <div ref={endRef} style={{ scrollMarginBottom: 96 }} />
      </main>

      <form className="composer" onSubmit={e => { e.preventDefault(); ask(q); }}>
        <input value={q} onChange={e => setQ(e.target.value)} placeholder="Ask a question…" aria-label="Question" maxLength={300} />
        {busy ? <button type="button" onClick={() => abort.current?.abort()}>Stop</button> : <button disabled={!q.trim()}>Send</button>}
      </form>
    </div>
  );
}
