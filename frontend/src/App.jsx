import { useState } from 'react'
import POS from './pages/POS.jsx'
import OrderSummary from './pages/OrderSummary.jsx'

export default function App() {
  const [view,  setView]  = useState('pos')     // 'pos' | 'summary'
  const [order, setOrder] = useState(null)

  return (
    <div className="h-full">
      {view === 'pos' && (
        <POS
          onOrderPlaced={(o) => { setOrder(o); setView('summary') }}
        />
      )}
      {view === 'summary' && order && (
        <OrderSummary
          order={order}
          onNew={() => { setOrder(null); setView('pos') }}
        />
      )}
    </div>
  )
}
