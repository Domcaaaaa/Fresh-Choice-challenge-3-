
import { useEffect, useState } from 'react'

function Waste({ location, products, refresh, onWaste }) {
  const [product, setProduct] = useState('')
  const [batch, setBatch] = useState('')
  const [batches, setBatches] = useState([])
  const [quantity, setQuantity] = useState('')
  const [reason, setReason] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [loadingBatches, setLoadingBatches] = useState(false)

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
          setBatch(previous =>
            data.some(item => String(item.id) === previous)
              ? previous
              : ''
          )
        }
      } catch (err) {
        if (active) {
          setError(err.message)
          setBatches([])
        }
      } finally {
        if (active) {
          setLoadingBatches(false)
        }
      }
    }

    fetchBatches()

    return () => {
      active = false
    }
  }, [location, product, refresh])

  const selectedBatch = batches.find(
    item => String(item.id) === batch
  )

  async function handleSubmit(event) {
    event.preventDefault()

    setMessage('')
    setError('')

    if (!selectedBatch) {
      setError('Please select a valid batch.')
      return
    }

    if (!Number.isInteger(Number(quantity)) || Number(quantity) <= 0) {
      setError('Please enter a positive whole number.')
      return
    }

    if (Number(quantity) > selectedBatch.remaining_quantity) {
      setError('Waste quantity exceeds available batch stock.')
      return
    }

    if (!reason.trim()) {
      setError('Please provide a reason.')
      return
    }

    setLoading(true)

    try {
      const response = await fetch('/api/stock/waste', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          batch_id: Number(batch),
          quantity: Number(quantity),
          reason: reason.trim(),
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.error || 'Failed to register waste')
      }

      setMessage('Waste registered successfully!')
      setQuantity('')
      setReason('')
      setBatch('')
      setLoadingBatches(true)

      onWaste()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="bg-white rounded-xl shadow mt-8 p-6">
      <h3 className="text-xl font-bold text-green-900 mb-4">
        Register Waste
      </h3>

      <form onSubmit={handleSubmit} className="space-y-4">

        <div>
          <label htmlFor="waste-product" className="font-bold">
            Product
          </label>

          <select
            id="waste-product"
            value={product}
            onChange={event => {
              setProduct(event.target.value)
              setBatch('')
              setBatches([])
              setMessage('')
              setError('')
              setLoadingBatches(Boolean(event.target.value))
            }}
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
          <label htmlFor="waste-batch" className="font-bold">
            Batch
          </label>

          <select
            id="waste-batch"
            value={batch}
            onChange={event => setBatch(event.target.value)}
            className="block w-full mt-2 p-3 border rounded-lg"
            required
            disabled={!product || loading || loadingBatches}
          >
            <option value="">
              {loadingBatches ? 'Loading batches...' : 'Select a batch'}
            </option>

            {batches.map(item => (
              <option key={item.id} value={item.id}>
                Batch #{item.id} - {item.remaining_quantity} units -
                Expiry: {item.expiry_date || 'N/A'}
              </option>
            ))}
          </select>

          {product && !loadingBatches && batches.length === 0 && !error && (
            <p className="text-gray-500 mt-2">
              No available batches found.
            </p>
          )}
        </div>

        {selectedBatch && (
          <p className="text-gray-600">
            Available batch quantity: {selectedBatch.remaining_quantity}
          </p>
        )}

        <div>
          <label htmlFor="waste-quantity" className="font-bold">
            Waste quantity
          </label>

          <input
            id="waste-quantity"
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
          <label htmlFor="waste-reason" className="font-bold">
            Reason
          </label>

          <textarea
            id="waste-reason"
            value={reason}
            onChange={event => setReason(event.target.value)}
            placeholder="For example: expired or damaged packaging"
            maxLength={300}
            rows={3}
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
          disabled={loading || loadingBatches || !batch}
          className="bg-green-800 text-white px-6 py-3 rounded-lg disabled:opacity-50"
        >
          {loading ? 'Registering...' : 'Register Waste'}
        </button>

      </form>
    </section>
  )
}

export default Waste
