
import { useEffect, useState } from 'react'
import Delivery from './Delivery'
import Sales from './Sales'
import Batches from './Batches'
import Waste from './Waste'

async function getData(path) {
  const response = await fetch(`/api${path}`)
  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.error || 'Request failed')
  }

  return data
}

function Inventory({ onLogout, onTickets }) {
  const [locations, setLocations] = useState([])
  const [location, setLocation] = useState('')
  const [stock, setStock] = useState([])
  const [alerts, setAlerts] = useState({
    low_stock: [],
    expiring_soon: [],
    expired: [],
  })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    getData('/locations')
      .then(data => {
        setLocations(data)

        if (data.length > 0) {
          setLocation(String(data[0].id))
        } else {
          setLoading(false)
        }
      })
      .catch(err => {
        setError(err.message)
        setLoading(false)
      })
  }, [])

  useEffect(() => {
    if (!location) return

    let active = true

    Promise.all([
      getData(`/stock?location=${location}`),
      getData(`/stock/alerts?location=${location}`),
    ])
      .then(([stockData, alertData]) => {
        if (!active) return
        setStock(stockData)
        setAlerts(alertData)
        setLoading(false)
      })
      .catch(err => {
        if (!active) return
        setError(err.message)
        setLoading(false)
      })

    return () => {
      active = false
    }
  }, [location, refresh])

  const totalUnits = stock.reduce(
    (total, product) => total + product.on_hand,
    0
  )

  return (
    <div className="min-h-screen bg-green-50">
      <header className="bg-green-800 text-white p-5 flex justify-between items-center">
        <h1 className="text-2xl font-bold">
          FreshChoice Staff
        </h1>

        <div className="flex gap-3">
          {onTickets && (
            <button
              onClick={onTickets}
              className="bg-white text-green-800 px-5 py-2 rounded-lg"
            >
              Support tickets
            </button>
          )}

          <button
            onClick={onLogout}
            className="bg-white text-green-800 px-5 py-2 rounded-lg"
          >
            Logout
          </button>
        </div>
      </header>

      <main className="p-8">
        <h2 className="text-3xl font-bold text-green-900">
          Inventory Management
        </h2>

        <p className="text-gray-600 mt-2">
          Manage supermarket stock and monitor inventory alerts.
        </p>

        <div className="mt-6">
          <label htmlFor="location" className="font-bold">
            Supermarket location
          </label>

          <select
            id="location"
            value={location}
            onChange={event => {
              setLoading(true)
              setError('')
              setLocation(event.target.value)
            }}
            className="block mt-2 p-3 border rounded-lg bg-white"
          >
            {locations.map(store => (
              <option key={store.id} value={store.id}>
                {store.name} - {store.town}
              </option>
            ))}
          </select>
        </div>

        {error && (
          <p className="text-red-600 mt-4">{error}</p>
        )}

        {loading && (
          <p className="mt-4">Loading inventory...</p>
        )}

        {!loading && !error && (
          <>
            <div className="grid grid-cols-2 lg:grid-cols-5 gap-4 mt-6">
              {[
                ['Products', stock.length, 'text-green-800'],
                ['Total units', totalUnits, 'text-green-800'],
                ['Low stock', alerts.low_stock.length, 'text-orange-600'],
                ['Expiring soon', alerts.expiring_soon.length, 'text-orange-600'],
                ['Expired batches', alerts.expired.length, 'text-red-600'],
              ].map(([label, value, color]) => (
                <div key={label} className="bg-white p-5 rounded-xl shadow">
                  <p className="text-gray-600">{label}</p>
                  <p className={`text-3xl font-bold ${color}`}>
                    {value}
                  </p>
                </div>
              ))}
            </div>
<Delivery
  key={`delivery-${location}`}
  location={location}
  products={stock}
  onDelivery={() => setRefresh(previous => previous + 1)}
/>

<Sales
  key={`sales-${location}`}
  location={location}
  products={stock}
  onSale={() => setRefresh(previous => previous + 1)}
/>
<Batches
  key={`batches-${location}`}
  location={location}
  products={stock}
  refresh={refresh}
/>
<Waste
  key={`waste-${location}`}
  location={location}
  products={stock}
  refresh={refresh}
  onWaste={() => setRefresh(previous => previous + 1)}
/>
            <section className="bg-white rounded-xl shadow mt-8 p-6">
              <h3 className="text-xl font-bold text-green-900 mb-4">
                Current Stock
              </h3>

              <div className="overflow-x-auto">
                <table className="w-full text-left">
                  <thead className="bg-green-100">
                    <tr>
                      <th className="p-3">Product</th>
                      <th className="p-3">Quantity</th>
                      <th className="p-3">Minimum stock</th>
                      <th className="p-3">Expiry date</th>
                      <th className="p-3">Status</th>
                    </tr>
                  </thead>

                  <tbody>
                    {stock.map(product => (
                      <tr
                        key={product.product_id}
                        className="border-b"
                      >
                        <td className="p-3">
                          {product.product_name}
                        </td>
                        <td className="p-3">
                          {product.on_hand}
                        </td>
                        <td className="p-3">
                          {product.min_level}
                        </td>
                        <td className="p-3">
                          {product.expiry_date || 'N/A'}
                        </td>
                        <td className="p-3">
                          {product.on_hand === 0 ? (
                            <span className="text-red-600 font-bold">
                              Out of stock
                            </span>
                          ) : product.on_hand <= product.min_level ? (
                            <span className="text-orange-600 font-bold">
                              Low stock
                            </span>
                          ) : (
                            <span className="text-green-700">
                              In stock
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="bg-white rounded-xl shadow mt-8 p-6">
              <h3 className="text-xl font-bold text-green-900 mb-4">
                Inventory Alerts
              </h3>

              {[
                ['Low stock', alerts.low_stock],
                ['Expiring soon', alerts.expiring_soon],
                ['Expired', alerts.expired],
              ].map(([label, items]) => (
                <div key={label} className="mb-5">
                  <h4 className="font-bold">{label}</h4>

                  {items.length === 0 ? (
                    <p className="text-gray-500">No alerts</p>
                  ) : (
                    items.map(item => (
                      <div
                        key={item.batch_id ?? item.product_id}
                        className="bg-orange-50 p-3 rounded-lg mt-2"
                      >
                        <p className="font-bold">
                          {item.product_name}
                        </p>
                        <p>
                          Quantity: {item.remaining_quantity ?? item.on_hand}
                        </p>
                        {item.expiry_date && (
                          <p>Expiry: {item.expiry_date}</p>
                        )}
                      </div>
                    ))
                  )}
                </div>
              ))}
            </section>
          </>
        )}
      </main>
    </div>
  )
}

export default Inventory
