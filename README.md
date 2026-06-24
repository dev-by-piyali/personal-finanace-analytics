# Smart Personal Finance Analytics

Smart Personal Finance Analytics is a full-stack web application for tracking personal finances, understanding spending behavior, and getting data-driven guidance.

## Application Overview

The platform is designed as a practical daily finance workspace. It helps users:

- Capture income and expense activity in one place
- Analyze trends across months and categories
- Understand savings behavior with clear KPIs
- Ask natural-language questions about financial health
- Preview likely next-month expenses through lightweight ML forecasting

The app has two deployable parts:

- Frontend (Vue 3 + Vite): user interface for dashboard, transactions, and AI chat.
- Backend (FastAPI + Supabase PostgreSQL): APIs for transaction management, dashboard analytics, ML prediction, and streaming AI responses.

## Core Capabilities

- Dashboard with key metrics, monthly trend charts, and category-level spending insights.
- Transaction management with create, edit, delete, and filtering by type, category, month, and search.
- AI financial assistant with session-aware streaming responses.
- Next-month expense prediction using a linear regression fallback strategy.

## Product Modules

### Dashboard Module

- Net savings and savings-rate summary
- Monthly income-versus-expense trend visualization
- Expense distribution by category with chart support
- Top spending categories ranked by amount
- Forecast card for next-month expected expense

### Transactions Module

- Create, update, and delete transactions
- Filter by type, category, and month
- Search by category or description text
- Category split analytics based on currently filtered data
- Date presentation in day/month/year format for readability

### AI Assistant Module

- Chat endpoint with server-sent streaming responses
- Session context retention for follow-up questions
- Responses grounded in computed user finance snapshot
- Focus on concise, practical, INR-based recommendations

## Architecture Summary

### Frontend Layer

- Vue 3 Composition API component architecture
- Central API client for backend communication
- Chart visualizations through Chart.js wrappers
- Responsive layout suitable for desktop and mobile

### Backend Layer

- FastAPI application exposing REST and streaming endpoints
- Supabase PostgreSQL persistence with asynchronous database access
- Startup bootstrap that creates schema and seeds demo data
- In-memory short chat session context keyed by session id

### Analytics and ML Layer

- Aggregation logic for totals, trends, category breakdown, and savings rate
- Expense forecasting using linear regression when enough history exists
- Average-based fallback prediction when historical data is limited

## API Surface (High Level)

- App and metadata
- Transaction CRUD and filtering
- Dashboard analytics
- Expense prediction
- AI chat streaming

Representative endpoints:

- GET /api/
- GET /api/meta/categories
- GET /api/transactions
- POST /api/transactions
- PUT /api/transactions/{tx_id}
- DELETE /api/transactions/{tx_id}
- GET /api/dashboard
- GET /api/predict/next-month
- POST /api/chat/stream

## Data and Business Rules

- Transaction types: income and expense
- Currency context: INR
- Category validation handled by backend
- Savings is computed as total income minus total expense
- Savings rate is computed from savings over total income
- Monthly filtering uses year-month keys derived from transaction date

## Persistence Behavior

- Backend connects to a Supabase PostgreSQL instance through `DATABASE_URL`
- Transactions table stores core fields and UTC creation timestamp
- Initial seed data covers six months to populate charts and metrics
- Schema is auto-created on first backend startup if it does not exist

## Security and Configuration Notes

- Gemini API key is read from environment variables in backend
- CORS origins are configurable through environment variables
- Sensitive keys should be stored only in environment files, never in source

## High-Level Flow

1. User interacts with the frontend on port 3000.
2. Frontend calls backend APIs on port 8000.
3. Backend reads/writes transaction data in Supabase PostgreSQL.
4. Backend computes analytics and predictions, then returns responses to the UI.

## Repository Layout

- frontend: Vue application, UI components, chart views, and API client
- backend: FastAPI server, analytics logic, AI streaming route, and Supabase PostgreSQL bootstrap

## Run and Setup Guides

- Frontend run/setup: see [frontend/README.md](frontend/README.md)
- Backend run/setup: see [backend/README.md](backend/README.md)
