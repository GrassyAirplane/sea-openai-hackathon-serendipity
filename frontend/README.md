# Serendipity frontend

This directory is the final Next.js frontend. Team experiments belong in the personal directories; integrate approved frontend work here.

Stack: Next.js App Router, TypeScript, Tailwind CSS, and ESLint. Requires Node.js 20.9+ and npm.

```powershell
cd frontend
npm ci
Copy-Item .env.example .env.local
npm run dev
```

Open http://localhost:3000. Run the FastAPI backend in a separate terminal on port 8000. `NEXT_PUBLIC_API_URL` configures the API base URL for browser requests and is embedded at build time. It must not contain secrets.

```powershell
npm run lint
npm run build
npm start
```

App routes live in `src/app/`.
