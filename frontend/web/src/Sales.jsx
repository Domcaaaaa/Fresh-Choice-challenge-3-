
import { useState } from 'react'

function Sales({ location, products, onSale }) {
  const [product, setProduct] = useState('')
  const [quantity, setQuantity] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const selectedProduct = products.find(
    item => String(item.product_id) === product
  )

  async function handleSubmit(event) {
    event.preventDefault()

    setMessage('')
    setError('')

    if (!location || !selectedProduct) {
      setError('Please select a location and product.')
      return
    }

    if (!Number.isInteger(Number(quantity)) || Number(quantity) <= 0) {
      setError('Please enter a positive whole number.')
      return
    }

    if (Number(quantity) > selectedProduct.on_hand) {
      setError('Insufficient stock available.')
      return
    }

    setLoading(true)

    try {
      const response = await fetch('/api/stock/sale', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          location_id: Number(location),
          product_id: Number(product),
          quantity: Number(quantity),
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.error || 'Sale failed')
      }

      setMessage('Sale registered successfully!')
      setQuantity('')
      onSale()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="bg-white rounded-xl shadow mt-8 p-6">
      <h3 className="text-xl font-bold text-green-900 mb-4">
        Register Sale
      </h3>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label htmlFor="sale-product" className="font-bold">
            Product
          </label>

          <select
            id="sale-product"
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
                disabled={item.on_hand === 0}
              >
                {item.product_name} ({item.on_hand} in stock)
              </option>
            ))}
          </select>
        </div>

        {selectedProduct && (
          <p className="text-gray-600">
            Current stock: {selectedProduct.on_hand} units
          </p>
        )}

        <div>
          <label htmlFor="sale-quantity" className="font-bold">
            Sale quantity
          </label>

          <input
            id="sale-quantity"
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
          {loading ? 'Registering...' : 'Register Sale'}
        </button>
      </form>
    </section>
  )
}

export default Sales
