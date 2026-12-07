
import { useState, useEffect } from 'react'

async function getData(path) {
  const response = await fetch(`/api${path}`)
  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.error || 'Unable to load data')
  }

  return data
}

function Shop({ onBack, backLabel = 'Back to Dashboard' }) {
  const [locations, setLocations] = useState([])
  const [location, setLocation] = useState('')
  const [products, setProducts] = useState([])
  const [stock, setStock] = useState([])
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('All')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Load supermarket locations and products
  useEffect(() => {
    let active = true

    async function loadShop() {
      try {
        const [locationData, productData] = await Promise.all([
          getData('/locations'),
          getData('/products')
        ])

        if (!active) return

        setLocations(locationData)
        setProducts(productData)

        if (locationData.length > 0) {
          setLocation(String(locationData[0].id))
        } else {
          setLoading(false)
        }
      } catch (err) {
        if (active) {
          setError(err.message)
          setLoading(false)
        }
      }
    }

    loadShop()

    return () => {
      active = false
    }
  }, [])

  // Load stock whenever the selected supermarket changes
  useEffect(() => {
    if (!location) return

    let active = true

    async function loadStock() {
      setLoading(true)
      setError('')
      setStock([])

      try {
        const data = await getData(`/stock?location=${location}`)

        if (active) {
          setStock(data)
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

    loadStock()

    return () => {
      active = false
    }
  }, [location])

  // Generate categories from the product catalogue
  const categories = [
    'All',
    ...new Set(products.map(product => product.category))
  ]

  // Filter products by search and category
  const filteredProducts = products.filter(product => {
    const matchesSearch = product.name
      .toLowerCase()
      .includes(search.toLowerCase().trim())

    const matchesCategory =
      category === 'All' || product.category === category

    return matchesSearch && matchesCategory
  })

  const selectedStore = locations.find(
    store => String(store.id) === location
  )

  return (
    <div className="min-h-screen bg-green-50">
      <header className="bg-green-800 text-white p-5 flex justify-between items-center">
        <h1 className="text-2xl font-bold">
          FreshChoice Shop
        </h1>

        <button
          type="button"
          onClick={onBack}
          className="bg-white text-green-800 px-5 py-2 rounded-lg hover:bg-green-100"
        >
          {backLabel}
        </button>
      </header>

      <main className="p-8">
        <h2 className="text-3xl font-bold text-green-900">
          Browse our products
        </h2>

        <p className="text-gray-600 mt-2">
          Find products at your selected supermarket.
        </p>

        {/* Supermarket selection */}
        <section className="bg-white p-5 rounded-xl shadow mt-6">
          <label
            htmlFor="shop-location"
            className="block font-bold text-green-800 mb-2"
          >
            Select supermarket
          </label>

          <select
            id="shop-location"
            value={location}
            onChange={event => {
              setLoading(true)
              setLocation(event.target.value)
            }}
            className="w-full border rounded-lg p-3"
          >
            {locations.map(store => (
              <option key={store.id} value={store.id}>
                {store.name} - {store.town}
              </option>
            ))}
          </select>

          {selectedStore && (
            <p className="text-gray-600 text-sm mt-3">
              Opening hours: {selectedStore.opening_hours}
            </p>
          )}
        </section>

        {/* Search and category filters */}
        <section className="flex flex-col md:flex-row gap-4 mt-6">
          <input
            type="search"
            aria-label="Search products"
            placeholder="Search products..."
            value={search}
            onChange={event => setSearch(event.target.value)}
            className="flex-1 bg-white border rounded-lg p-3"
          />

          <select
            aria-label="Product category"
            value={category}
            onChange={event => setCategory(event.target.value)}
            className="bg-white border rounded-lg p-3"
          >
            {categories.map(item => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </section>

        {/* Loading and error messages */}
        {loading && (
          <p className="mt-6 text-gray-600">
            Loading products...
          </p>
        )}

        {error && (
          <p role="alert" className="mt-6 text-red-600">
            {error}
          </p>
        )}

        {!loading && !error && (
          <>
            <p className="mt-6 text-gray-600">
              {filteredProducts.length} products found
            </p>

            <p className="text-sm text-gray-500 mt-1">
              Recorded stock may include expired items.
              Check availability with store staff.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mt-4">
              {filteredProducts.map(product => {
                const stockItem = stock.find(
                  item => item.product_id === product.id
                )

                const quantity = stockItem?.on_hand ?? 0

                return (
                  <article
                    key={product.id}
                    className="bg-white p-6 rounded-xl shadow"
                  >
                    <p className="text-sm text-gray-500">
                      {product.category}
                    </p>

                    <h3 className="text-xl font-bold text-green-800 mt-2">
                      {product.name}
                    </h3>

                    <p className="text-2xl font-bold text-green-700 mt-3">
                      €{Number(product.price).toFixed(2)}
                    </p>

                    <p className="mt-3 text-gray-700">
                      Recorded stock: {quantity} units
                    </p>

                    <div className="border-t mt-4 pt-4 text-gray-600">
                      <p>Aisle: {product.aisle}</p>
                      <p>Shelf: {product.shelf}</p>

                      <p className="mt-3">
                        Allergens:{' '}
                        {product.allergens?.length
                          ? product.allergens.join(', ')
                          : 'None listed'}
                      </p>

                      <p className="text-xs mt-1">
                        Always check the product packaging.
                      </p>

                      <div className="flex flex-wrap gap-2 mt-3">
                        {product.dietary_tags?.map(tag => (
                          <span
                            key={tag}
                            className="bg-green-100 text-green-800 text-sm px-3 py-1 rounded-full"
                          >
                            {tag}
                          </span>
                        ))}
                      </div>
                    </div>
                  </article>
                )
              })}
            </div>

            {filteredProducts.length === 0 && (
              <p className="text-gray-600 mt-6">
                No products match your search.
              </p>
            )}
          </>
        )}
      </main>
    </div>
  )
}

export default Shop
