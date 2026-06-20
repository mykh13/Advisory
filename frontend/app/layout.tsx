import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Advisory Platform",
  description: "Secure, scalable, sustainable advisory platform prototype",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
