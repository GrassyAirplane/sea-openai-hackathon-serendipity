import Link from 'next/link';
import DailyCheckIn from '@/components/DailyCheckIn';
import styles from '@/components/DailyCheckIn.module.css';
export default function DailyPage(){return <div className={styles.dailyPage}><nav className={styles.topNav}><Link href="/" className={styles.wordmark}>Serendipity</Link><Link href="/">← Back</Link></nav><main className={styles.dailyMain}><DailyCheckIn/></main></div>}
