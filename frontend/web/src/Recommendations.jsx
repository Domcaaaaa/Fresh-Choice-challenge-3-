
import { useState, useEffect } from 'react'

function Recommendations({ customer, location }) {
  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const customerId = customer?.id

  useEffect(() => {
    if (!customerId || !location) return

    let active = true

    async function loadRecommendations() {
      setLoading(true)
      setError('')
      setProducts([])

      try {
        const params = new URLSearchParams({
          customer: customerId,
          location: location,
          limit: 5
        })

        const response = await fetch(
          `/api/recommendations?${params}`
        )

        const data = await response.json()

        if (!response.ok) {
          throw new Error(
            data.error || 'Unable to load recommendations'
          )
        }

        const items = Array.isArray(data) ? data : data.value

        if (!Array.isArray(items)) {
          throw new Error('Invalid recommendations response')
        }

        if (active) {
          setProducts(items)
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

    loadRecommendations()

    return () => {
      active = false
    }
  }, [customerId, location])

  if (!customerId || !location) return null

  return (
    <section className="mt-10">
      <h2 className="text-2xl font-bold text-green-900">
        Recommended Products
      </h2>

      <p className="text-gray-600 mt-2 mb-5">
        Personalized product suggestions based on your
        saved preferences.
      </p>

      {loading && (
        <p>Loading recommendations...</p>
      )}

      {error && (
        <p role="alert" className="text-red-600">
          {error}
        </p>
      )}

      {!loading && !error && products.length === 0 && (
        <p>No recommended products found.</p>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
        {products.map(product => (
          <article
            key={product.id}
            className="bg-white p-5 rounded-xl shadow"
          >
            <p className="text-sm text-gray-500">
              {product.category}
            </p>

            <h3 className="font-bold text-lg text-green-900">
              {product.name}
            </h3>

            <p className="text-green-700 font-bold mt-2">
              €{Number(product.price).toFixed(2)}
            </p>

            <p className="text-sm mt-2">
              Aisle: {product.aisle} | Shelf: {product.shelf}
            </p>

            <p className="text-sm text-green-700 mt-2">
              {product.dietary_tags?.join(', ') || 'No dietary tags'}
            </p>

            <p className="text-sm text-gray-600 mt-2">
              Allergens: {product.allergens?.join(', ') || 'None listed'}
            </p>
          </article>
        ))}
      </div>

      <p className="text-sm text-gray-500 mt-4">
        Always check product packaging for allergens
        and expiry dates.
      </p>
    </section>
  )
}

export default Recommendations
