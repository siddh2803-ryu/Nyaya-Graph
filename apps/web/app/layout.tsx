import type { Metadata } from "next";
import "./globals.css";
import { RoleSwitcher } from "@/components/RoleSwitcher";
import { ToastProvider } from "@/components/Toast";
import { Footer } from "@/components/Footer";

export const metadata: Metadata = {
  title: "NyayaGraph: Judicial Order Integrity and Temporal Verification",
  description:
    "Cryptographic authentication and temporal case-state DAG verification for Indian court orders under RFC 6962 Merkle tree proofs and Ed25519 bench digital signatures.",
  icons: {
    icon: [
      { url: "/favicon.svg", type: "image/svg+xml" },
      { url: "/favicon.ico", sizes: "any" },
    ],
    apple: "/favicon.svg",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-surface-50 text-text-900 font-sans antialiased flex flex-col justify-between">
        <ToastProvider>
          <RoleSwitcher />
          <main className="pt-14 min-h-[calc(100vh-3.5rem)] flex-1">{children}</main>
          <Footer />
        </ToastProvider>
      </body>
    </html>
  );
}
