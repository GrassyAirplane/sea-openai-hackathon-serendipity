import Link from 'next/link';
import SimulationOutcomes from '@/components/SimulationOutcomes';
export default function WorldPage() { return <main style={{ padding: '32px clamp(20px,5vw,80px)', background: '#f6f5eb', minHeight: '100vh' }}><nav style={{ marginBottom: 40 }}><Link href="/">← Serendipity</Link></nav><SimulationOutcomes /></main>; }
