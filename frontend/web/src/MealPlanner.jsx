
import { useState, useEffect } from 'react'
import Recommendations from './Recommendations'

function MealPlanner({ customer, onBack, onPreferences }) {
  const [locations, setLocations] = useState([])
  const [location, setLocation] = useState('')
  const [days, setDays] = useState(3)
  const [meals, setMeals] = useState([])
  const [notes, setNotes] = useState([])
  const [loading, setLoading] = useState(false)
  const [locationsLoading, setLocationsLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true

    async function loadLocations() {
      try {
        const response = await fetch('/api/locations')
        const data = await response.json()

        if (!response.ok) {
          throw new Error(data.error || 'Unable to load supermarkets')
        }

        if (active) {
          setLocations(data)

          if (data.length > 0) {
            setLocation(String(data[0].id))
          }
        }
      } catch (err) {
        if (active) setError(err.message)
      } finally {
        if (active) setLocationsLoading(false)
      }
    }

    loadLocations()

    return () => {
      active = false
    }
  }, [])

  async function generateMealPlan(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setMeals([])
    setNotes([])

    try {
      const params = new URLSearchParams({
        customer: customer.id,
        location: location,
        days: days,
      })

      const response = await fetch(`/api/meal-plan?${params}`)
      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.error || 'Unable to generate meal plan')
      }

      if (!Array.isArray(data.meals)) {
        throw new Error('Invalid meal plan response')
      }

      setMeals(data.meals)
      setNotes(Array.isArray(data.notes) ? data.notes : [])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const mealDays = [...new Set(meals.map(meal => meal.day))]

  return (
    <div className="min-h-screen bg-gray-100">
      <header className="bg-green-800 text-white p-5 flex justify-between items-center">
        <h1 className="text-2xl font-bold">
          FreshChoice
        </h1>

        <button
          onClick={onBack}
          className="bg-white text-green-800 px-4 py-2 rounded-lg"
        >
          Back to Dashboard
        </button>
      </header>

      <main className="max-w-6xl mx-auto p-8">
        <h2 className="text-3xl font-bold text-green-800">
          Your Meal Planner
        </h2>

        <p className="text-gray-600 mt-2">
          Discover meal suggestions based on your saved
          preferences and supermarket stock.
        </p>

        <form
          onSubmit={generateMealPlan}
          className="bg-white rounded-xl shadow p-6 mt-6"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label
                htmlFor="meal-location"
                className="block font-semibold mb-2"
              >
                Select supermarket
              </label>

              <select
                id="meal-location"
                value={location}
                onChange={event => {
                  setLocation(event.target.value)
                  setMeals([])
                  setNotes([])
                }}
                disabled={loading || locationsLoading}
                className="w-full border rounded-lg p-3"
              >
                <option value="" disabled>
                  Select a supermarket
                </option>

                {locations.map(store => (
                  <option key={store.id} value={store.id}>
                    {store.name} - {store.town}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="meal-days"
                className="block font-semibold mb-2"
              >
                Number of days
              </label>

              <select
                id="meal-days"
                value={days}
                onChange={event => {
                  setDays(Number(event.target.value))
                  setMeals([])
                  setNotes([])
                }}
                disabled={loading}
                className="w-full border rounded-lg p-3"
              >
                {[1, 2, 3, 4, 5, 6, 7].map(day => (
                  <option key={day} value={day}>
                    {day} {day === 1 ? 'day' : 'days'}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex flex-wrap gap-4 mt-6">
            <button
              type="submit"
              disabled={loading || locationsLoading || !location}
              className="bg-green-800 text-white px-6 py-3 rounded-lg hover:bg-green-700 disabled:opacity-50"
            >
              {loading ? 'Generating...' : 'Generate Meal Plan'}
            </button>

            <button
              type="button"
              onClick={onPreferences}
              className="border border-green-800 text-green-800 px-6 py-3 rounded-lg hover:bg-green-50"
            >
              Edit Preferences
            </button>
          </div>
        </form>

        {error && (
          <p role="alert" className="text-red-600 mt-6">
            {error}
          </p>
        )}

        {notes.length > 0 && (
          <div className="bg-yellow-50 border border-yellow-300 text-yellow-800 rounded-lg p-4 mt-6">
            {notes.map(note => (
              <p key={note}>{note}</p>
            ))}
          </div>
        )}

        {meals.length > 0 && (
          <section className="mt-8">
            <h3 className="text-2xl font-bold text-green-800">
              Your Meal Suggestions
            </h3>

            <p className="text-sm text-gray-600 mt-2">
              Amounts are for one person per meal; the product
              under each line is the pack to buy. These are
              suggestions, not complete nutritional meal plans. Always check product
              packaging for allergens and expiry dates.
            </p>

            {mealDays.map(day => (
              <div key={day} className="mt-6">
                <h4 className="text-xl font-bold text-green-800 mb-4">
                  Day {day}
                </h4>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                  {meals
                    .filter(meal => meal.day === day)
                    .map(meal => (
                      <article
                        key={`${meal.day}-${meal.meal}`}
                        className="bg-white rounded-xl shadow p-6"
                      >
                        <h5 className="text-lg font-bold text-green-800 mb-4">
                          {meal.meal}
                        </h5>

                        {meal.products.length === 0 ? (
                          <p className="text-gray-500">
                            No suitable products found.
                          </p>
                        ) : (
                          <ul className="space-y-3">
                            {meal.products
                              .filter((product, index, list) =>
                                list.findIndex(item => item.id === product.id) === index
                              )
                              .map(product => (
                              <li
                                key={product.id}
                                className="border-b pb-2"
                              >
                                <p className="font-medium">
                                  {product.portion && (
                                    <span className="text-green-800">
                                      {product.portion}
                                    </span>
                                  )}{' '}
                                  {product.name
                                    .replace(/\s*\((\d+ pack|bunch)\)$/, '')
                                    .replace(/\s*\d+(\.\d+)?\s?(kg|g|ml|l|L)$/, '')}
                                </p>

                                <p className="text-sm text-gray-500">
                                  Buy: {product.name}
                                </p>
                              </li>
                            ))}
                          </ul>
                        )}
                      </article>
                    ))}
                </div>
              </div>
            ))}
          </section>
        )}
        <Recommendations
  customer={customer}
  location={location}
/>
      </main>
    </div>
  )
}

export default MealPlanner
