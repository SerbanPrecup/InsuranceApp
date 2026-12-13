import { Navigate, createBrowserRouter } from 'react-router-dom'
import { AppLayout } from './components/AppLayout'
import { BrokersPage } from './features/admin/BrokersPage'
import { CurrenciesPage } from './features/admin/CurrenciesPage'
import { FeesPage } from './features/admin/FeesPage'
import { ReportsPage } from './features/admin/ReportsPage'
import { RiskFactorsPage } from './features/admin/RiskFactorsPage'
import { ClientDetailPage } from './features/broker/ClientDetailPage'
import { ClientsPage } from './features/broker/ClientsPage'
import { NewPolicyWizard } from './features/broker/NewPolicyWizard'
import { PoliciesPage } from './features/broker/PoliciesPage'
import { PolicyDetailPage } from './features/broker/PolicyDetailPage'

export const router = createBrowserRouter([
  {
    element: <AppLayout />,
    children: [
      { index: true, element: <Navigate to="/broker/clients" replace /> },
      { path: 'broker/clients', element: <ClientsPage /> },
      { path: 'broker/clients/:id', element: <ClientDetailPage /> },
      { path: 'broker/policies', element: <PoliciesPage /> },
      { path: 'broker/policies/new', element: <NewPolicyWizard /> },
      { path: 'broker/policies/:id', element: <PolicyDetailPage /> },
      { path: 'admin/reports', element: <ReportsPage /> },
      { path: 'admin/brokers', element: <BrokersPage /> },
      { path: 'admin/currencies', element: <CurrenciesPage /> },
      { path: 'admin/fees', element: <FeesPage /> },
      { path: 'admin/risk-factors', element: <RiskFactorsPage /> },
      { path: '*', element: <Navigate to="/broker/clients" replace /> },
    ],
  },
])
