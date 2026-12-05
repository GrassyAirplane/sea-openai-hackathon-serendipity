import type { Metadata } from 'next';
import './globals.css';
export const metadata: Metadata = { title: 'Serendipity · A little more possible', description: 'An interactive product prototype for your personal serendipity agent.' };
export default function RootLayout({ children }: Readonly<{children: React.ReactNode}>) { return <html lang="en"><body>{children}</body></html>; }
