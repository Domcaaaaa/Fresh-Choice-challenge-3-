
import { useState, useEffect } from 'react'

function Preferences({ customer, onBack }) {
  const [dietaryTags, setDietaryTags] = useState([])
  const [allergies, setAllergies] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const dietaryOptions = [
    'vegetarian',
    'vegan',
    'gluten-free',
  ]

  const allergyOptions = [
    'nuts',
    'milk',
    'gluten',
    'eggs',
    'soy',
  ]

  useEffect(() => {
    let active = true

    async function loadPreferences() {
      try {
        const response = await fetch(
          `/api/customers/${customer.id}/preferences`
        )

        const data = await response.json()

        if (!response.ok) {
          throw new Error(data.error || 'Unable to load preferences')
        }

        if (active) {
          setDietaryTags(data.dietary_tags || [])
          setAllergies(data.allergies || [])
        }
      } catch (err) {
        if (active) setError(err.message)
      } finally {
        if (active) setLoading(false)
      }
    }

    loadPreferences()

    return () => {
      active = false
    }
  }, [customer.id])

  function toggleOption(option, setter) {
    setter(previous =>
      previous.includes(option)
        ? previous.filter(item => item !== option)
        : [...previous, option]
    )

    setMessage('')
  }

  async function savePreferences(event) {
    event.preventDefault()
    setSaving(true)
    setMessage('')
    setError('')

    try {
      const response = await fetch(
        `/api/customers/${customer.id}/preferences`,
        {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            dietary_tags: dietaryTags,
            allergies: allergies,
          }),
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.error || 'Unable to save preferences')
      }

      setMessage('Preferences saved successfully!')
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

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

      <main className="max-w-3xl mx-auto p-8">
        <h2 className="text-3xl font-bold text-green-800">
          My Preferences
        </h2>

        <p className="text-gray-600 mt-2">
          Manage your dietary preferences and allergies
          for personalized recommendations.
        </p>

        {loading ? (
          <p className="mt-6">Loading preferences...</p>
        ) : (
          <form onSubmit={savePreferences}>
            <section className="bg-white rounded-xl shadow p-6 mt-6">
              <h3 className="text-xl font-bold text-green-800 mb-4">
                Dietary Preferences
              </h3>

              {[...new Set([...dietaryOptions, ...dietaryTags])].map(option => (
                <label
                  key={option}
                  className="flex items-center gap-3 mb-3 capitalize"
                >
                  <input
                    type="checkbox"
                    checked={dietaryTags.includes(option)}
                    onChange={() =>
                      toggleOption(option, setDietaryTags)
                    }
                    disabled={saving}
                  />
                  {option}
                </label>
              ))}
            </section>

            <section className="bg-white rounded-xl shadow p-6 mt-6">
              <h3 className="text-xl font-bold text-green-800 mb-4">
                Allergies
              </h3>

              {[...new Set([...allergyOptions, ...allergies])].map(option => (
                <label
                  key={option}
                  className="flex items-center gap-3 mb-3 capitalize"
                >
                  <input
                    type="checkbox"
                    checked={allergies.includes(option)}
                    onChange={() =>
                      toggleOption(option, setAllergies)
                    }
                    disabled={saving}
                  />
                  {option}
                </label>
              ))}

              <p className="text-sm text-gray-500 mt-4">
                Always check product packaging for allergen information.
              </p>
            </section>

            {message && (
              <p role="status" className="text-green-700 mt-4">
                {message}
              </p>
            )}

            <button
              type="submit"
              disabled={saving || Boolean(error && !message)}
              className="bg-green-800 text-white px-6 py-3 rounded-lg mt-6 hover:bg-green-700 disabled:opacity-50"
            >
              {saving ? 'Saving...' : 'Save Preferences'}
            </button>
          </form>
        )}

        {error && (
          <p role="alert" className="text-red-600 mt-4">
            {error}
          </p>
        )}
      </main>
    </div>
  )
}

export default Preferences
