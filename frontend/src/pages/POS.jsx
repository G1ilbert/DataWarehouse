import { useEffect, useMemo, useState } from 'react'
import BranchSelector from '../components/BranchSelector.jsx'
import MenuGrid from '../components/MenuGrid.jsx'
import Cart from '../components/Cart.jsx'
import { createOrder, fetchBranches, fetchChannels, fetchMenu, fetchPromotions } from '../api.js'

export default function POS({ onOrderPlaced }) {
  const [branches,   setBranches]   = useState([])
  const [channels,   setChannels]   = useState([])
  const [menu,       setMenu]       = useState([])
  const [promotions, setPromotions] = useState([])
  const [branch,     setBranch]     = useState('')
  const [channel,    setChannel]    = useState('CH001')
  const [promotion,  setPromotion]  = useState('PR000')
  const [cart,       setCart]       = useState([])     // [{menu_id, menu_name, size, base_price, qty, has_mochi}]
  const [submitting, setSubmitting] = useState(false)
  const [error,      setError]      = useState(null)
  const [loadError,  setLoadError]  = useState(null)

  // load catalogs once
  useEffect(() => {
    Promise.all([fetchBranches(), fetchChannels(), fetchMenu(), fetchPromotions()])
      .then(([b, c, m, p]) => {
        setBranches(b); setChannels(c); setMenu(m); setPromotions(p)
        if (b.length && !branch) setBranch(b[0].branch_id)
      })
      .catch((e) => setLoadError(e?.message || 'load failed'))
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const discountPct = useMemo(() => {
    const p = promotions.find((x) => x.promotion_id === promotion)
    return p ? Number(p.discount_pct) : 0
  }, [promotion, promotions])

  function addToCart(item) {
    setCart((c) => {
      const existing = c.find((x) => x.menu_id === item.menu_id)
      if (existing) return c.map((x) => x.menu_id === item.menu_id ? { ...x, qty: x.qty + 1 } : x)
      return [...c, { ...item, qty: 1 }]
    })
  }
  const inc = (id) => setCart((c) => c.map((x) => x.menu_id === id ? { ...x, qty: Math.min(x.qty + 1, 99) } : x))
  const dec = (id) => setCart((c) => c.flatMap((x) => x.menu_id === id ? (x.qty <= 1 ? [] : [{ ...x, qty: x.qty - 1 }]) : [x]))
  const rm  = (id) => setCart((c) => c.filter((x) => x.menu_id !== id))

  async function submit() {
    setError(null); setSubmitting(true)
    try {
      const payload = {
        branch_id:    branch,
        channel_id:   channel,
        promotion_id: promotion,
        items: cart.map((x) => ({ menu_id: x.menu_id, qty: x.qty, size: x.size, add_mochi: !!x.has_mochi })),
      }
      const order = await createOrder(payload)
      setCart([])
      onOrderPlaced(order)
    } catch (e) {
      const detail = e?.response?.data?.detail || e?.message || 'submit failed'
      setError(typeof detail === 'string' ? detail : JSON.stringify(detail))
    } finally {
      setSubmitting(false)
    }
  }

  if (loadError) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="bg-red-50 border border-red-200 rounded-lg p-6 max-w-md">
          <h2 className="font-semibold text-red-900 mb-1">โหลด catalog ไม่ได้</h2>
          <p className="text-sm text-red-700">{loadError}</p>
          <p className="text-xs text-red-600 mt-2">— Backend อาจยังไม่ start. ลอง `docker compose up backend`</p>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full flex flex-col">
      <BranchSelector
        branches={branches} value={branch} onChange={setBranch}
        channels={channels} channel={channel} onChannelChange={setChannel}
        promotions={promotions} promotion={promotion} onPromotionChange={setPromotion}
      />
      <div className="flex-1 flex overflow-hidden">
        <MenuGrid menu={menu} onAdd={addToCart} />
        <Cart
          items={cart}
          onIncrement={inc} onDecrement={dec} onRemove={rm}
          onSubmit={submit} submitting={submitting}
          canSubmit={!!branch && !!channel}
          discountPct={discountPct}
        />
      </div>
      {error && (
        <div className="px-6 py-2 bg-red-50 border-t border-red-200 text-sm text-red-700">
          ⚠ {error}
        </div>
      )}
    </div>
  )
}
