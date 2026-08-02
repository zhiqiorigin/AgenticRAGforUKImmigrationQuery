import { Navigate, createBrowserRouter } from 'react-router-dom'
import { ErrorBoundary } from './ErrorBoundary'
import { LegacyConversationRedirect } from './LegacyConversationRedirect'
import { PublicLayout } from '../layouts/PublicLayout'
import { WorkspaceLayout } from '../layouts/WorkspaceLayout'
import { AssistantView } from '../views/assistant'
import { ApplicationView } from '../views/application'
import { OverviewView } from '../views/overview'
import { PolicyLibraryView } from '../views/policy-library'
import { AboutView, CasesView, EvaluationView, LandingView, LoginView, RegisterView, ServicesView } from '../views/public'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <PublicLayout />,
    errorElement: <ErrorBoundary />,
    children: [
      { index: true, element: <LandingView /> },
      { path: 'services', element: <ServicesView /> },
      { path: 'evaluation', element: <EvaluationView /> },
      { path: 'process', element: <Navigate to="/evaluation" replace /> },
      { path: 'cases', element: <CasesView /> },
      { path: 'pricing', element: <Navigate to="/" replace /> },
      { path: 'about', element: <AboutView /> },
      { path: 'login', element: <LoginView /> },
      { path: 'register', element: <RegisterView /> },
    ],
  },
  {
    path: '/workspace',
    element: <WorkspaceLayout />,
    errorElement: <ErrorBoundary />,
    children: [
      { index: true, element: <Navigate to="/workspace/overview" replace /> },
      { path: 'overview', element: <OverviewView /> },
      { path: 'assistant', element: <AssistantView /> },
      { path: 'assistant/:conversationId', element: <AssistantView /> },
      { path: 'conversations', element: <Navigate to="/workspace/assistant" replace /> },
      { path: 'conversations/:conversationId', element: <LegacyConversationRedirect /> },
      { path: 'application', element: <ApplicationView /> },
      { path: 'policies', element: <PolicyLibraryView /> },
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
])
