import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = { title: "Agent 学习项目", description: "FastAPI Agent reference project" };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="zh-CN"><body>{children}</body></html>;
}
