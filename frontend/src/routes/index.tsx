import { createBrowserRouter, Navigate } from 'react-router-dom'
import { AppLayout } from '@/layouts/AppLayout'
import { AuthLayout } from '@/layouts/AuthLayout'
import { PrivateRoute } from './PrivateRoute'
import { AdminRoute } from './AdminRoute'
import { BillingRoute } from './BillingRoute'

import Login from '@/pages/Login'
import Dashboard from '@/pages/Dashboard'

import ClientList from '@/pages/clients/ClientList'
import ClientForm from '@/pages/clients/ClientForm'
import ClientDetail from '@/pages/clients/ClientDetail'

import PortList from '@/pages/ports/PortList'
import PortForm from '@/pages/ports/PortForm'

import ExportList from '@/pages/exports/ExportList'
import ExportForm from '@/pages/exports/ExportForm'
import ExportDetail from '@/pages/exports/ExportDetail'

import ImportList from '@/pages/imports/ImportList'
import ImportForm from '@/pages/imports/ImportForm'
import ImportDetail from '@/pages/imports/ImportDetail'

import DeconsolidationList from '@/pages/deconsolidations/DeconsolidationList'
import DeconsolidationForm from '@/pages/deconsolidations/DeconsolidationForm'
import DeconsolidationDetail from '@/pages/deconsolidations/DeconsolidationDetail'

import BillingList from '@/pages/billing/BillingList'
import ReceiptBuilder from '@/pages/billing/ReceiptBuilder'
import ReceiptList from '@/pages/billing/ReceiptList'
import CompletedList from '@/pages/completed/CompletedList'

import ReportsPage from '@/pages/reports/ReportsPage'

import UserList from '@/pages/users/UserList'
import UserForm from '@/pages/users/UserForm'

export const router = createBrowserRouter([
  {
    element: <AuthLayout />,
    children: [{ path: '/login', element: <Login /> }],
  },
  {
    element: <PrivateRoute />,
    children: [
      {
        element: <AppLayout />,
        children: [
          { path: '/', element: <Navigate to="/dashboard" replace /> },
          { path: '/dashboard', element: <Dashboard /> },
          { path: '/clients', element: <ClientList /> },
          { path: '/clients/new', element: <ClientForm /> },
          { path: '/clients/:id', element: <ClientDetail /> },
          { path: '/clients/:id/edit', element: <ClientForm /> },
          { path: '/ports', element: <PortList /> },
          { path: '/ports/new', element: <PortForm /> },
          { path: '/ports/:id/edit', element: <PortForm /> },
          { path: '/exports', element: <ExportList /> },
          { path: '/exports/new', element: <ExportForm /> },
          { path: '/exports/:id', element: <ExportDetail /> },
          { path: '/exports/:id/edit', element: <ExportForm /> },
          { path: '/imports', element: <ImportList /> },
          { path: '/imports/new', element: <ImportForm /> },
          { path: '/imports/:id', element: <ImportDetail /> },
          { path: '/imports/:id/edit', element: <ImportForm /> },
          { path: '/deconsolidations', element: <DeconsolidationList /> },
          { path: '/deconsolidations/new', element: <DeconsolidationForm /> },
          { path: '/deconsolidations/:id', element: <DeconsolidationDetail /> },
          { path: '/deconsolidations/:id/edit', element: <DeconsolidationForm /> },
          {
            element: <BillingRoute />,
            children: [
              { path: '/billing', element: <BillingList /> },
              { path: '/billing/receipts', element: <ReceiptList /> },
              { path: '/billing/receipts/new', element: <ReceiptBuilder /> },
            ],
          },
          { path: '/completed', element: <CompletedList /> },
          { path: '/users', element: <UserList /> },
          { path: '/users/new', element: <UserForm /> },
          {
            element: <AdminRoute />,
            children: [{ path: '/reports', element: <ReportsPage /> }],
          },
        ],
      },
    ],
  },
])
