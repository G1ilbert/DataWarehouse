export default function OrderSummary({ order, onNew }) {
  const ts = new Date(order.order_timestamp)
  return (
    <div className="h-full flex items-center justify-center p-6 bg-gray-50">
      <div className="bg-white rounded-2xl shadow-lg max-w-md w-full overflow-hidden">
        <header className="bg-bear-500 text-white px-6 py-5 text-center">
          <div className="text-4xl mb-1">✓</div>
          <h1 className="text-xl font-bold">สั่งออเดอร์สำเร็จ</h1>
          <p className="text-sm opacity-90 mt-1">{ts.toLocaleString('th-TH')}</p>
        </header>

        <div className="px-6 py-4 border-b border-gray-100">
          <p className="text-xs text-gray-500 uppercase tracking-wider mb-1">Order ID</p>
          <p className="font-mono text-sm text-gray-900">{order.order_id}</p>
        </div>

        <div className="px-6 py-4 max-h-64 overflow-y-auto">
          {order.items.map((it) => (
            <div key={it.order_item_id} className="flex justify-between py-2 border-b border-gray-50 last:border-0">
              <div className="flex-1">
                <p className="text-sm text-gray-900">{it.menu_id} × {it.qty}</p>
                <p className="text-xs text-gray-500">
                  ฿{Number(it.unit_price).toFixed(2)} / unit
                  {Number(it.discount_amount) > 0 && ` · −฿${Number(it.discount_amount).toFixed(2)}`}
                </p>
              </div>
              <p className="text-sm font-semibold text-gray-900">
                ฿{Number(it.line_total).toFixed(2)}
              </p>
            </div>
          ))}
        </div>

        <div className="px-6 py-4 bg-gray-50 flex justify-between items-center">
          <span className="text-gray-700 font-semibold">ยอดสุทธิ</span>
          <span className="text-2xl font-bold text-bear-700">
            ฿{Number(order.total_amount).toFixed(2)}
          </span>
        </div>

        <div className="px-6 py-4">
          <button
            onClick={onNew}
            className="w-full bg-bear-500 hover:bg-bear-600 text-white font-semibold rounded-lg py-3 transition"
          >
            สั่งออเดอร์ใหม่
          </button>
        </div>
      </div>
    </div>
  )
}
