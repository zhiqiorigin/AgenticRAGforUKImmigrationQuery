import { RouterProvider, type RouterProviderProps } from 'react-router-dom'
import { router as defaultRouter } from './routes/router'
import './App.css'

function App({ router }: { router?: RouterProviderProps['router'] }) {
  return <RouterProvider router={router ?? defaultRouter} />
}

export default App
