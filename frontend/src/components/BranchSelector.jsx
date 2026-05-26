export default function BranchSelector({ branches, value, onChange, channels, channel, onChannelChange, promotions, promotion, onPromotionChange }) {
  return (
    <div className="bg-white border-b border-gray-200 px-6 py-3 flex flex-wrap items-center gap-4">
      <div className="flex items-center gap-2">
        <span className="text-2xl">🐻</span>
        <h1 className="text-lg font-semibold text-bear-900">Bearhouse POS</h1>
      </div>

      <div className="flex items-center gap-2">
        <label className="text-sm text-gray-600">สาขา</label>
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm bg-white focus:ring-2 focus:ring-bear-500 focus:border-transparent"
        >
          <option value="">-- เลือกสาขา --</option>
          {branches.map((b) => (
            <option key={b.branch_id} value={b.branch_id}>
              {b.branch_name} ({b.region})
            </option>
          ))}
        </select>
      </div>

      <div className="flex items-center gap-2">
        <label className="text-sm text-gray-600">ช่องทาง</label>
        <div className="flex gap-1">
          {channels.map((c) => (
            <button
              key={c.channel_id}
              onClick={() => onChannelChange(c.channel_id)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition
                ${channel === c.channel_id
                  ? 'bg-bear-500 text-white'
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'}`}
            >
              {c.channel_name}
            </button>
          ))}
        </div>
      </div>

      <div className="flex items-center gap-2 ml-auto">
        <label className="text-sm text-gray-600">โปรโมชัน</label>
        <select
          value={promotion}
          onChange={(e) => onPromotionChange(e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm bg-white focus:ring-2 focus:ring-bear-500 focus:border-transparent"
        >
          {promotions.map((p) => (
            <option key={p.promotion_id} value={p.promotion_id}>
              {p.promo_name} {Number(p.discount_pct) > 0 ? `(-${p.discount_pct}%)` : ''}
            </option>
          ))}
        </select>
      </div>
    </div>
  )
}
