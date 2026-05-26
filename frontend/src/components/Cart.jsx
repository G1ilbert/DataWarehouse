export default function Cart({ items, onIncrement, onDecrement, onRemove, onSubmit, submitting, canSubmit, discountPct }) {
  const subtotal = items.reduce(
    (sum, it) => sum + Number(it.base_price) * it.qty,
    0,
  )
  const discount = subtotal * (Number(discountPct) || 0) / 100
  const total = subtotal - discount

  return (
    <aside className="w-80 bg-white border-l border-gray-200 flex flex-col">
      <header className="px-5 py-4 border-b border-gray-200">
        <h2 className="font-semibold text-gray-900">ตะกร้า ({items.length})</h2>
      </header>

      <div className="flex-1 overflow-y-auto p-4 space-y-2">
        {items.length === 0 && (
          <p className="text-sm text-gray-400 text-center py-12">
            ยังไม่มีรายการ — แตะเมนูทางซ้ายเพื่อเพิ่ม
          </p>
        )}
        {items.map((it) => (
          <div key={it.menu_id} className="bg-gray-50 rounded-lg p-3 flex items-start gap-2">
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-900 truncate">
                {it.menu_name}
              </p>
              <p className="text-xs text-gray-500">
                {it.size !== 'NA' ? `${it.size} · ` : ''}฿{Number(it.base_price).toFixed(0)}
              </p>
            </div>
            <div className="flex items-center gap-1.5">
              <button
                onClick={() => onDecrement(it.menu_id)}
                className="w-6 h-6 rounded bg-white border border-gray-300 text-gray-600 hover:bg-gray-100"
              >−</button>
              <span className="w-5 text-center text-sm font-semibold">{it.qty}</span>
              <button
                onClick={() => onIncrement(it.menu_id)}
                className="w-6 h-6 rounded bg-white border border-gray-300 text-gray-600 hover:bg-gray-100"
              >+</button>
            </div>
            <button
              onClick={() => onRemove(it.menu_id)}
              className="text-gray-400 hover:text-red-500 text-lg leading-none px-1"
              title="ลบ"
            >×</button>
          </div>
        ))}
      </div>

      <footer className="border-t border-gray-200 p-4 space-y-2">
        <Row label="ราคารวม" value={subtotal} />
        {discount > 0 && (
          <Row label={`ส่วนลด ${discountPct}%`} value={-discount} className="text-bear-600" />
        )}
        <Row label="ยอดสุทธิ" value={total} bold />

        <button
          onClick={onSubmit}
          disabled={!canSubmit || submitting || items.length === 0}
          className="w-full mt-2 bg-bear-500 hover:bg-bear-600 disabled:bg-gray-300 disabled:cursor-not-allowed text-white font-semibold rounded-lg py-3 transition"
        >
          {submitting ? 'กำลังส่ง...' : 'สั่งออเดอร์'}
        </button>
      </footer>
    </aside>
  )
}

function Row({ label, value, bold = false, className = '' }) {
  return (
    <div className={`flex justify-between text-sm ${bold ? 'font-bold text-gray-900 text-base' : 'text-gray-600'} ${className}`}>
      <span>{label}</span>
      <span>฿{Number(value).toFixed(2)}</span>
    </div>
  )
}
