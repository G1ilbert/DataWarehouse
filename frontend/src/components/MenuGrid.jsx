import { useMemo } from 'react'

const CATEGORY_ORDER = ['ชานม', 'ชาผลไม้', 'ช็อกโกแลต', 'โยเกิร์ต', 'ขนม']

export default function MenuGrid({ menu, onAdd }) {
  // group by drink name → list of size variants
  const grouped = useMemo(() => {
    const byCategory = {}
    for (const cat of CATEGORY_ORDER) byCategory[cat] = {}
    for (const item of menu) {
      const cat = byCategory[item.category] ??= {}
      const drinks = cat[item.menu_name] ??= []
      drinks.push(item)
    }
    return byCategory
  }, [menu])

  return (
    <div className="flex-1 p-6 overflow-y-auto">
      {CATEGORY_ORDER.map((cat) => {
        const drinks = grouped[cat]
        if (!drinks || Object.keys(drinks).length === 0) return null
        return (
          <section key={cat} className="mb-8">
            <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">
              {cat}
            </h2>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
              {Object.entries(drinks).map(([name, variants]) => (
                <DrinkCard key={name} name={name} variants={variants} onAdd={onAdd} />
              ))}
            </div>
          </section>
        )
      })}
    </div>
  )
}

function DrinkCard({ name, variants, onAdd }) {
  const sortedVariants = [...variants].sort((a, b) => {
    const order = { S: 0, M: 1, NA: 2 }
    return (order[a.size] ?? 9) - (order[b.size] ?? 9)
  })
  const hasMochi = variants[0]?.has_mochi

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-4 hover:shadow-md transition flex flex-col">
      <div className="flex-1">
        <h3 className="font-semibold text-gray-900 text-sm leading-tight mb-1">
          {name}
        </h3>
        {hasMochi && (
          <span className="inline-block text-xs bg-bear-100 text-bear-700 px-2 py-0.5 rounded-full">
            🍡 mochi
          </span>
        )}
      </div>
      <div className="flex gap-1.5 mt-3">
        {sortedVariants.map((v) => (
          <button
            key={v.menu_id}
            onClick={() => onAdd(v)}
            className="flex-1 bg-bear-50 hover:bg-bear-100 text-bear-700 rounded-lg py-2 text-xs font-semibold transition"
          >
            {v.size === 'NA' ? '' : v.size}{' '}฿{Number(v.base_price).toFixed(0)}
          </button>
        ))}
      </div>
    </div>
  )
}
