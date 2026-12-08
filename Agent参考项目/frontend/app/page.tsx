"use client";

import { FormEvent, useEffect, useState } from "react";

const API = ""; // Same-origin /api: Next rewrites in dev, Nginx routes in production.
type Conversation = { id: string; title: string };
type Message = { id: string; role: string; content: string };

export default function Home() {
  const [token, setToken] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [conversation, setConversation] = useState("");
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [prompt, setPrompt] = useState("");
  const [notice, setNotice] = useState("这是学习界面。模型 API 需要在后端配置。");

  useEffect(() => { setToken(localStorage.getItem("agent_token") || ""); }, []);

  async function auth(path: string) {
    const response = await fetch(`${API}/api/v1/auth/${path}`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const body = await response.json();
    if (!response.ok) { setNotice(body.detail || "请求失败"); return; }
    if (path === "login") {
      localStorage.setItem("agent_token", body.access_token);
      setToken(body.access_token);
      setNotice("登录成功");
      await refreshConversations(body.access_token);
    } else setNotice("注册成功，请登录");
  }

  async function refreshConversations(access = token) {
    const response = await fetch(`${API}/api/v1/conversations`, { headers: { Authorization: `Bearer ${access}` } });
    if (response.ok) setConversations(await response.json());
  }

  async function newConversation() {
    const response = await fetch(`${API}/api/v1/conversations`, {
      method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ title: "新会话" }),
    });
    if (!response.ok) { setNotice("创建会话失败"); return; }
    const item = await response.json();
    setConversation(item.id); setMessages([]); await refreshConversations();
  }

  async function openConversation(item: Conversation) {
    setConversation(item.id);
    const response = await fetch(`${API}/api/v1/conversations/${item.id}/messages`, { headers: { Authorization: `Bearer ${token}` } });
    if (response.ok) setMessages(await response.json());
  }

  async function send(event: FormEvent) {
    event.preventDefault();
    if (!conversation || !prompt.trim()) { setNotice("先创建会话，再输入问题"); return; }
    const text = prompt; setPrompt("");
    setMessages((prev) => [...prev, { id: crypto.randomUUID(), role: "user", content: text }, { id: "streaming", role: "assistant", content: "" }]);
    const response = await fetch(`${API}/api/v1/conversations/${conversation}/chat/stream`, {
      method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ content: text }),
    });
    if (!response.ok || !response.body) { setNotice("模型请求失败；检查服务端设置和日志"); return; }
    const reader = response.body.getReader(); const decoder = new TextDecoder(); let buffer = "";
    while (true) {
      const { value, done } = await reader.read(); if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const events = buffer.split("\n\n"); buffer = events.pop() || "";
      for (const eventText of events) {
        const line = eventText.split("\n").find((x) => x.startsWith("data: "));
        if (!line) continue;
        const event = JSON.parse(line.slice(6));
        if (event.type === "delta") setMessages((prev) => prev.map((m) => m.id === "streaming" ? { ...m, content: m.content + event.content } : m));
        if (event.type === "error") setNotice(event.message);
      }
    }
    setMessages((prev) => prev.filter((m) => m.id !== "streaming" || m.content));
    await refreshConversations();
  }

  function logout() { localStorage.removeItem("agent_token"); setToken(""); setMessages([]); setConversations([]); setConversation(""); }

  if (!token) return <main className="shell column" style={{ maxWidth: 440 }}>
    <h1>Agent 学习项目</h1><p className="muted">注册时用户会写入 PostgreSQL，登录返回 JWT。</p>
    <input className="input" placeholder="邮箱" value={email} onChange={(e) => setEmail(e.target.value)} />
    <input className="input" placeholder="密码（至少 10 位）" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
    <div className="row"><button className="button" onClick={() => auth("register")}>注册</button><button className="button secondary" onClick={() => auth("login")}>登录</button></div>
    <p className="muted">{notice}</p>
  </main>;

  return <main className="shell">
    <header className="row" style={{ justifyContent: "space-between" }}><div><h1>Agent 聊天</h1><p className="muted">参考项目界面；API 和数据逻辑在 FastAPI 后端。</p></div><button className="button secondary" onClick={logout}>退出</button></header>
    <div className="row" style={{ alignItems: "stretch", marginTop: 18 }}>
      <aside className="column" style={{ width: 220 }}><button className="button" onClick={newConversation}>新建会话</button><button className="button secondary" onClick={() => refreshConversations()}>刷新列表</button>
        {conversations.map((item) => <button key={item.id} className="input" onClick={() => openConversation(item)}>{item.title}</button>)}
      </aside>
      <section className="column" style={{ flex: 1 }}>
        <div className="messages">{messages.map((m) => <div key={m.id} className={`bubble ${m.role === "user" ? "user" : "assistant"}`}>{m.content || "…"}</div>)}</div>
        <form className="column" onSubmit={send}><textarea rows={3} placeholder="输入消息" value={prompt} onChange={(e) => setPrompt(e.target.value)} /><button className="button">发送</button></form>
        <p className="muted">{notice}</p>
      </section>
    </div>
  </main>;
}
