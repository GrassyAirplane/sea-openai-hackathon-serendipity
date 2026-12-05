import Link from 'next/link';
import OrchestratorCheckIn from '@/components/OrchestratorCheckIn';
import styles from '@/components/DailyCheckIn.module.css';
export default function OrchestratorPage(){return <div className={styles.dailyPage}><nav className={styles.topNav}><Link className={styles.wordmark} href="/">Serendipity</Link><Link href="/daily">Personal check-in →</Link></nav><main className={styles.dailyMain}><OrchestratorCheckIn/></main></div>}
