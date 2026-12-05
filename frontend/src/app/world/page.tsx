import Link from 'next/link';
import SimulationOutcomes from '@/components/SimulationOutcomes';
export default function WorldPage() { return <main style={{ padding: '32px clamp(20px,5vw,80px)', background: '#eee6f0', minHeight: '100vh' }}><nav style={{ marginBottom: 40 }}><Link href="/">← Sia.</Link></nav><SimulationOutcomes /></main>; }
