import type { Metadata } from "next";
import "./globals.css";
import { RoleSwitcher } from "@/components/RoleSwitcher";
import { ToastProvider } from "@/components/Toast";

export const metadata: Metadata = {
  title: "NyayaGraph - Judicial Order Integrity & Temporal Verification",
  description:
    "Check in under 3 seconds whether an Indian court order is genuine down to the word and legally in force.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-surface-50 text-text-900 font-sans antialiased">
        <ToastProvider>
          <RoleSwitcher />
          <main className="pt-14 min-h-[calc(100vh-3.5rem)]">{children}</main>
        </ToastProvider>
      </body>
    </html>
  );
}
