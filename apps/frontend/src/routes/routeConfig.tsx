import { Navigate, type RouteObject } from 'react-router-dom'
import { ErrorBoundary } from './ErrorBoundary'
import { LegacyConversationRedirect } from './LegacyConversationRedirect'
import { PublicLayout } from '../layouts/PublicLayout'
import { WorkspaceLayout } from '../layouts/WorkspaceLayout'
import { PortalView } from '../views/public/portal/PortalView'
import { ServicesView } from '../views/public/services/ServicesView'
import { EvaluationView } from '../views/public/evaluation/EvaluationView'
import { CasesView } from '../views/public/cases/CasesView'
import { AboutView } from '../views/public/about/AboutView'

const lazyLoginView = async () => {
  const { LoginView } = await import('../views/public/login/LoginView')
  return { Component: LoginView }
}
const lazyRegisterView = async () => {
  const { RegisterView } = await import('../views/public/register/RegisterView')
  return { Component: RegisterView }
}
const lazyOverviewView = async () => {
  const { OverviewView } = await import('../views/overview')
  return { Component: OverviewView }
}
const lazyAssistantView = async () => {
  const { AssistantView } = await import('../views/assistant')
  return { Component: AssistantView }
}
const lazyApplicationView = async () => {
  const { ApplicationView } = await import('../views/application')
  return { Component: ApplicationView }
}
const lazyPolicyLibraryView = async () => {
  const { PolicyLibraryView } = await import('../views/policy-library')
  return { Component: PolicyLibraryView }
}

/**
 * Shared route definitions. This module must remain browser-independent so
 * the SSR entry can create a static router without evaluating browser APIs.
 */
export const routes: RouteObject[] = [
  {
    path: '/',
    element: <PublicLayout />,
    errorElement: <ErrorBoundary />,
    children: [
      { index: true, Component: PortalView },
      { path: 'services', Component: ServicesView },
      { path: 'evaluation', Component: EvaluationView },
      { path: 'process', element: <Navigate to="/evaluation" replace /> },
      { path: 'cases', Component: CasesView },
      { path: 'pricing', element: <Navigate to="/" replace /> },
      { path: 'about', Component: AboutView },
      { path: 'login', lazy: lazyLoginView },
      { path: 'register', lazy: lazyRegisterView },
    ],
  },
  {
    path: '/workspace',
    element: <WorkspaceLayout />,
    errorElement: <ErrorBoundary />,
    children: [
      { index: true, element: <Navigate to="/workspace/overview" replace /> },
      { path: 'overview', lazy: lazyOverviewView },
      { path: 'assistant', lazy: lazyAssistantView },
      { path: 'assistant/:conversationId', lazy: lazyAssistantView },
      { path: 'conversations', element: <Navigate to="/workspace/assistant" replace /> },
      { path: 'conversations/:conversationId', element: <LegacyConversationRedirect /> },
      { path: 'application', lazy: lazyApplicationView },
      { path: 'policies', lazy: lazyPolicyLibraryView },
      { path: 'materials', element: <Navigate to="/workspace/application?tab=materials" replace /> },
      { path: 'policy-library', element: <Navigate to="/workspace/policies" replace /> },
      { path: 'review', element: <Navigate to="/workspace/assistant" replace /> },
      {
        path: 'operations',
        lazy: async () => {
          const { OperationsView } = await import('../views/operations')
          return { Component: OperationsView }
        },
      },
    ],
  },
  { path: '/overview', element: <Navigate to="/workspace/overview" replace /> },
  { path: '/assistant', element: <Navigate to="/workspace/assistant" replace /> },
  { path: '/conversations', element: <Navigate to="/workspace/assistant" replace /> },
  { path: '/conversations/:conversationId', element: <LegacyConversationRedirect /> },
  { path: '/materials', element: <Navigate to="/workspace/application?tab=materials" replace /> },
  { path: '/policy-library', element: <Navigate to="/workspace/policies" replace /> },
  { path: '/review', element: <Navigate to="/workspace/assistant" replace /> },
  { path: '/operations', element: <Navigate to="/workspace/operations" replace /> },
]
