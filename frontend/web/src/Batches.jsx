
import { useEffect, useState } from 'react'

function Batches({ location, products, refresh }) {
  const [product, setProduct] = useState('')
  const [batches, setBatches] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!location || !product) return

    let active = true

    async function fetchBatches() {
      try {
        const response = await fetch(
          `/api/stock/batches?location=${location}&product=${product}`
        )

        const data = await response.json()

        if (!response.ok) {
          throw new Error(data.error || 'Failed to load batches')
        }

        if (active) {
          setBatches(data)
          setError('')
        }
      } catch (err) {
        if (active) {
          setError(err.message)
        }
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    fetchBatches()

    return () => {
      active = false
    }
  }, [location, product, refresh])

  const totalQuantity = batches.reduce(
    (total, batch) => total + batch.remaining_quantity,
    0
  )

  return (
    <section className="bg-white rounded-xl shadow mt-8 p-6">
      <h3 className="text-xl font-bold text-green-900 mb-4">
        Product Batch Details
      </h3>

      <label htmlFor="batch-product" className="font-bold">
        Select product
      </label>

      <select
        id="batch-product"
        value={product}
        onChange={event => {
          setProduct(event.target.value)
          setBatches([])
          setError('')
          setLoading(Boolean(event.target.value))
        }}
        className="block w-full mt-2 p-3 border rounded-lg"
      >
        <option value="">Select a product</option>

        {products.map(item => (
          <option
            key={item.product_id}
            value={item.product_id}
          >
            {item.product_name}
          </option>
        ))}
      </select>

      {loading && (
        <p className="mt-4">Loading batches...</p>
      )}

      {error && (
        <p className="text-red-600 mt-4">{error}</p>
      )}

      {product && !loading && !error && (
        <>
          <div className="grid grid-cols-2 gap-4 mt-6">
            <div className="bg-green-50 p-4 rounded-lg">
              <p className="text-gray-600">Active batches</p>
              <p className="text-2xl font-bold text-green-800">
                {batches.length}
              </p>
            </div>

            <div className="bg-green-50 p-4 rounded-lg">
              <p className="text-gray-600">Total quantity</p>
              <p className="text-2xl font-bold text-green-800">
                {totalQuantity}
              </p>
            </div>
          </div>

          {batches.length === 0 ? (
            <p className="text-gray-500 mt-4">
              No active batches found.
            </p>
          ) : (
            <div className="overflow-x-auto mt-6">
              <table className="w-full text-left">
                <thead className="bg-green-100">
                  <tr>
                    <th className="p-3">Batch ID</th>
                    <th className="p-3">Remaining quantity</th>
                    <th className="p-3">Expiry date</th>
                  </tr>
                </thead>

                <tbody>
                  {batches.map(batch => (
                    <tr key={batch.id} className="border-b">
                      <td className="p-3">{batch.id}</td>
                      <td className="p-3">
                        {batch.remaining_quantity}
                      </td>
                      <td className="p-3">
                        {batch.expiry_date || 'N/A'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </section>
  )
}

export default Batches
