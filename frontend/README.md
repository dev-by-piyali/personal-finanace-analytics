# Frontend (Vue + Vite)

## Basic Requirements

- Node.js 18+
- npm 9+

## Run the Frontend

1. Install dependencies:

```bash
npm install
```

2. Start the development server:

```bash
npm run dev
```

3. Open the app at:

```text
http://localhost:3000
```

## Optional Commands

- Build production bundle:

```bash
npm run build
```

- Preview production bundle locally:

```bash
npm run preview
```

## Notes

- Backend should be running at `http://localhost:8000`.
- Backend should be configured with a valid Supabase PostgreSQL `DATABASE_URL`.
- API base URL is read from `VITE_BACKEND_URL`.
