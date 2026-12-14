import { Navigate, createBrowserRouter } from 'react-router-dom'
import { AppLayout } from './components/AppLayout'

// Pages load on first visit, so heavy dependencies (Recharts, the date pickers)
// stay out of the initial bundle.
export const router = createBrowserRouter([
  {
    element: <AppLayout />,
    children: [
      { index: true, element: <Navigate to="/broker/clients" replace /> },
      {
        path: 'broker/clients',
        lazy: () => import('./features/broker/ClientsPage').then((m) => ({ Component: m.ClientsPage })),
      },
      {
        path: 'broker/clients/:id',
        lazy: () => import('./features/broker/ClientDetailPage').then((m) => ({ Component: m.ClientDetailPage })),
      },
      {
        path: 'broker/policies',
        lazy: () => import('./features/broker/PoliciesPage').then((m) => ({ Component: m.PoliciesPage })),
      },
      {
        path: 'broker/policies/new',
        lazy: () => import('./features/broker/NewPolicyWizard').then((m) => ({ Component: m.NewPolicyWizard })),
      },
      {
        path: 'broker/policies/:id',
        lazy: () => import('./features/broker/PolicyDetailPage').then((m) => ({ Component: m.PolicyDetailPage })),
      },
      {
        path: 'admin/reports',
        lazy: () => import('./features/admin/ReportsPage').then((m) => ({ Component: m.ReportsPage })),
      },
      {
        path: 'admin/brokers',
        lazy: () => import('./features/admin/BrokersPage').then((m) => ({ Component: m.BrokersPage })),
      },
      {
        path: 'admin/currencies',
        lazy: () => import('./features/admin/CurrenciesPage').then((m) => ({ Component: m.CurrenciesPage })),
      },
      {
        path: 'admin/fees',
        lazy: () => import('./features/admin/FeesPage').then((m) => ({ Component: m.FeesPage })),
      },
      {
        path: 'admin/risk-factors',
        lazy: () => import('./features/admin/RiskFactorsPage').then((m) => ({ Component: m.RiskFactorsPage })),
      },
      { path: '*', element: <Navigate to="/broker/clients" replace /> },
    ],
  },
])
