import type { Metadata } from "next";
import { Space_Grotesk, Inter, Noto_Serif } from "next/font/google";
import "./globals.css";

const spaceGrotesk = Space_Grotesk({
  variable: "--font-space-grotesk",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
});

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  weight: ["400", "500", "600"],
});

const notoSerif = Noto_Serif({
  variable: "--font-noto-serif",
  subsets: ["latin"],
  weight: ["400", "700", "900"],
});

export const metadata: Metadata = {
  title: "ResumeDojo - Career Intelligence. No Mercy.",
  description:
    "AI-powered resume intelligence toolkit. Upload your resume and get brutal, precise feedback.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <head>
        <link
          href="https://fonts.googleapis.com/icon?family=Material+Icons"
          rel="stylesheet"
        />
      </head>
      <body
        className={`${spaceGrotesk.variable} ${inter.variable} ${notoSerif.variable}`}
        style={
          {
            "--font-headline": "var(--font-space-grotesk)",
            "--font-body": "var(--font-inter)",
            "--font-kanji": "var(--font-noto-serif)",
          } as React.CSSProperties
        }
      >
        {children}
      </body>
    </html>
  );
}

