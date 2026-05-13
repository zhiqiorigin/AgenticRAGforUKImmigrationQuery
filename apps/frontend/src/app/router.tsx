import { Navigate, createBrowserRouter } from 'react-router-dom'
import { ErrorBoundary } from './ErrorBoundary'
import { LegacyConversationRedirect } from './LegacyConversationRedirect'
import { PublicLayout } from '../layouts/PublicLayout'
import { WorkspaceLayout } from '../layouts/WorkspaceLayout'
import { AssistantView } from '../views/assistant'
import { ConversationsView } from '../views/conversations'
import { LandingView } from '../views/landing'
import { MaterialsView } from '../views/materials'
import { OperationsView } from '../views/operations'
import { OverviewView } from '../views/overview'
import { PolicyLibraryView } from '../views/policy-library'
import { ReliabilityReviewView } from '../views/reliability-review'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <PublicLayout />,
    errorElement: <ErrorBoundary />,
    children: [{ index: true, element: <LandingView /> }],
  },
  {
    path: '/workspace',
    element: <WorkspaceLayout />,
    errorElement: <ErrorBoundary />,
    children: [
      { index: true, element: <Navigate to="/workspace/overview" replace /> },
      { path: 'overview', element: <OverviewView /> },
      { path: 'assistant', element: <AssistantView /> },
      { path: 'conversations', element: <ConversationsView /> },
      { path: 'conversations/:conversationId', element: <AssistantView /> },
      { path: 'materials', element: <MaterialsView /> },
      { path: 'policy-library', element: <PolicyLibraryView /> },
      { path: 'review', element: <ReliabilityReviewView /> },
      { path: 'operations', element: <OperationsView /> },
    ],
  },
  { path: '/overview', element: <Navigate to="/workspace/overview" replace /> },
  { path: '/assistant', element: <Navigate to="/workspace/assistant" replace /> },
  { path: '/conversations', element: <Navigate to="/workspace/conversations" replace /> },
  { path: '/conversations/:conversationId', element: <LegacyConversationRedirect /> },
  { path: '/materials', element: <Navigate to="/workspace/materials" replace /> },
  { path: '/policy-library', element: <Navigate to="/workspace/policy-library" replace /> },
  { path: '/review', element: <Navigate to="/workspace/review" replace /> },
  { path: '/operations', element: <Navigate to="/workspace/operations" replace /> },
])
