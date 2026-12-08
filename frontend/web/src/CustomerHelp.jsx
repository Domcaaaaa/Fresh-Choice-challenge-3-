import { useState, useEffect } from 'react'
import Chatbot from './Chatbot'

function CustomerHelp({
  onBack,
  backLabel = 'Back to Homepage',
  customer = null,
}) {
  const [faqs, setFaqs] = useState([])
  const [locations, setLocations] = useState([])
const [locationError, setLocationError] = useState('')
const [locationLoading, setLocationLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Load FAQs from the backend
  useEffect(() => {
    let active = true

    async function loadFaqs() {
      try {
        const response = await fetch('/api/faq')
        const data = await response.json()

        if (!response.ok) {
          throw new Error(data.error || 'Unable to load FAQs')
        }

        if (active) {
          setFaqs(data)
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

    loadFaqs()

    return () => {
      active = false
    }
  }, [])
// Load supermarket locations
useEffect(() => {
  let active = true

  async function loadLocations() {
    try {
      const response = await fetch('/api/locations')
      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.error || 'Unable to load locations')
      }

      if (active) {
        setLocations(data)
      }
    } catch (err) {
      if (active) {
        setLocationError(err.message)
      }
    } finally {
      if (active) {
        setLocationLoading(false)
      }
    }
  }

  loadLocations()

  return () => {
    active = false
  }
}, [])
  // Filter FAQs using the search input
  const filteredFaqs = faqs.filter(faq => {
    const query = search.toLowerCase().trim()

    return (
      faq.question.toLowerCase().includes(query) ||
      faq.answer.toLowerCase().includes(query) ||
      faq.keywords?.some(keyword =>
        keyword.toLowerCase().includes(query)
      )
    )
  })

  return (
    <div className="min-h-screen bg-green-50">
      <header className="bg-green-800 text-white p-5 flex justify-between items-center">
        <h1 className="text-2xl font-bold">
          FreshChoice Customer Help
        </h1>

        <button
          type="button"
          onClick={onBack}
          className="bg-white text-green-800 px-5 py-2 rounded-lg hover:bg-green-100"
        >
          {backLabel}
        </button>
      </header>

      <main className="p-8 max-w-5xl mx-auto">
        <h2 className="text-3xl font-bold text-green-900">
          How can we help you?
        </h2>

        <p className="text-gray-600 mt-2">
          Find answers and get assistance with your shopping.
        </p>

        {/* Frequently asked questions */}
        <section className="bg-white p-6 rounded-xl shadow mt-8">
          <h3 className="text-2xl font-bold text-green-800">
            Frequently Asked Questions
          </h3>

          <input
            type="search"
            aria-label="Search frequently asked questions"
            placeholder="Search for a question..."
            value={search}
            onChange={event => setSearch(event.target.value)}
            className="w-full border rounded-lg p-3 mt-4"
          />

          {loading && (
            <p className="text-gray-600 mt-4">
              Loading questions...
            </p>
          )}

          {error && (
            <p role="alert" className="text-red-600 mt-4">
              {error}
            </p>
          )}

          {!loading && !error && (
            <div className="mt-4">
              {filteredFaqs.map(faq => (
                <details
                  key={faq.id}
                  className="border-b py-4"
                >
                  <summary className="font-bold text-green-800 cursor-pointer">
                    {faq.question}
                  </summary>

                  <p className="text-gray-600 mt-3">
                    {faq.answer}
                  </p>
                </details>
              ))}

              {filteredFaqs.length === 0 && (
                <p className="text-gray-600">
                  No matching questions found.
                </p>
              )}
            </div>
          )}
        </section>
        {/* Store information */}
<section className="bg-white p-6 rounded-xl shadow mt-8">
  <h3 className="text-2xl font-bold text-green-800">
    Store Information
  </h3>

  <p className="text-gray-600 mt-2">
    Find your nearest FreshChoice supermarket
    and check its opening hours.
  </p>

  {locationLoading && (
    <p className="mt-4 text-gray-600">
      Loading supermarket locations...
    </p>
  )}

  {locationError && (
    <p role="alert" className="mt-4 text-red-600">
      {locationError}
    </p>
  )}

  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-6">
    {locations.map(store => (
      <article
        key={store.id}
        className="bg-green-50 border border-green-200 p-5 rounded-xl"
      >
        <h4 className="font-bold text-lg text-green-800">
          {store.name}
        </h4>

        <p className="text-gray-600 mt-2">
          {store.town}
        </p>

        <p className="font-bold text-green-800 mt-4">
          Opening hours
        </p>

        <p className="text-gray-600 mt-1">
          {store.opening_hours}
        </p>
      </article>
    ))}
  </div>

  {!locationLoading && !locationError && locations.length === 0 && (
    <p className="text-gray-600 mt-4">
      No supermarket locations available.
    </p>
  )}
</section>
<Chatbot locations={locations} customer={customer} />

      </main>
    </div>
  )
}

export default CustomerHelp