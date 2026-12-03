
import { useState } from 'react'

function Delivery({ location, products, onDelivery }) {
  const [product, setProduct] = useState('')
  const [quantity, setQuantity] = useState('')
  const [expiry, setExpiry] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()

    setMessage('')
    setError('')

    if (!location || !product) {
      setError('Please select a location and product.')
      return
    }

    if (!Number.isInteger(Number(quantity)) || Number(quantity) <= 0) {
      setError('Please enter a positive whole number.')
      return
    }

    setLoading(true)

    try {
      const response = await fetch('/api/stock/delivery', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          location_id: Number(location),
          product_id: Number(product),
          quantity: Number(quantity),
          expiry_date: expiry || null,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.error || 'Delivery failed')
      }

      setMessage('Delivery registered successfully!')
      setQuantity('')
      setExpiry('')
      onDelivery()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="bg-white rounded-xl shadow mt-8 p-6">
      <h3 className="text-xl font-bold text-green-900 mb-4">
        Register Delivery
      </h3>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label htmlFor="delivery-product" className="font-bold">
            Product
          </label>

          <select
            id="delivery-product"
            value={product}
            onChange={event => setProduct(event.target.value)}
            className="block w-full mt-2 p-3 border rounded-lg"
            required
            disabled={loading}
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
        </div>

        <div>
          <label htmlFor="delivery-quantity" className="font-bold">
            Delivery quantity
          </label>

          <input
            id="delivery-quantity"
            type="number"
            min="1"
            step="1"
            value={quantity}
            onChange={event => setQuantity(event.target.value)}
            className="block w-full mt-2 p-3 border rounded-lg"
            required
            disabled={loading}
          />
        </div>

        <div>
          <label htmlFor="delivery-expiry" className="font-bold">
            Expiry date (optional)
          </label>

          <input
            id="delivery-expiry"
            type="date"
            value={expiry}
            onChange={event => setExpiry(event.target.value)}
            className="block w-full mt-2 p-3 border rounded-lg"
            disabled={loading}
          />
        </div>

        {error && (
          <p className="text-red-600">{error}</p>
        )}

        {message && (
          <p className="text-green-700">{message}</p>
        )}

        <button
          type="submit"
          disabled={loading || !location}
          className="bg-green-800 text-white px-6 py-3 rounded-lg disabled:opacity-50"
        >
          {loading ? 'Registering...' : 'Register Delivery'}
        </button>
      </form>
    </section>
  )
}

export default Delivery
