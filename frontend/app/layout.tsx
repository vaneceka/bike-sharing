import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import Image from "next/image";
import Link from "next/link";
import AuthNav from "@/app/_components/AuthNav";



const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

//meta-data browser update 
export const metadata: Metadata = {
  title: "Bike Sharing",
  description: "Secure Bike-Sharing Web Application",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <header>
          <div className="navbar bg-base-100 shadow-sm">
            <div className="shrink-0">
              <Link href="/">
                <Image src="/logo.png" alt="logo" width={100} height={30} />
              </Link>
            </div>
            <div className="flex min-w-0 flex-1 justify-end">
              <AuthNav />
            </div>
          </div>
        </header>

        {children}
      </body>
    </html>
  );
}
