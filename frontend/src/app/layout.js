import "./globals.css";

export const metadata = {
  title: "AEGIS OSINT Threat Monitoring Engine",
  description: "Cross-platform OSINT threat intelligence monitoring system featuring Next.js App Router, PostgreSQL database, and Gemini AI threat assessment.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className="bg-[#f8fafc] text-slate-900 min-h-screen antialiased">
        {children}
      </body>
    </html>
  );
}
