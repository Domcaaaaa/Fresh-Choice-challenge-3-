
import { useState } from 'react'

function Chatbot({ locations = [], customer = null }) {
  const [messages, setMessages] = useState([
    {
      sender: 'bot',
      text: 'Welcome to FreshChoice! How can we help you today?',
    },
  ])

  const [message, setMessage] = useState('')
  const [location, setLocation] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function sendMessage(event) {
    event.preventDefault()

    const question = message.trim()

    if (!question || loading) return

    setMessages(previous => [
      ...previous,
      { sender: 'customer', text: question },
    ])

    setMessage('')
    setLoading(true)
    setError('')

    try {
      const body = {
        message: question,
      }

      if (location) {
        body.location_id = Number(location)
      }

      if (customer?.id) {
        body.customer_id = customer.id
      }

      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(body),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.error || 'Unable to send message')
      }

      if (typeof data.reply !== 'string') {
        throw new Error('Invalid chatbot response')
      }

      setMessages(previous => [
        ...previous,
        { sender: 'bot', text: data.reply },
      ])
    } catch (err) {
      setError(err.message)
      setMessage(question)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="bg-white rounded-xl shadow mt-8 overflow-hidden">
      <header className="bg-green-800 text-white p-5">
        <h3 className="text-2xl font-bold">
          FreshChoice Customer Assistant
        </h3>

        <p className="text-green-100 mt-1">
          Ask us about products, stock and supermarket information.
        </p>

        <p className="text-sm text-green-100 mt-2">
          Automated answers may be limited. Contact staff if you need additional assistance.
        </p>
      </header>

      <div className="p-6">
        <label className="block font-bold text-green-800">
          Select your supermarket

          <select
            value={location}
            onChange={event => setLocation(event.target.value)}
            disabled={loading}
            className="block w-full border rounded-lg p-3 mt-2 font-normal"
          >
            <option value="">No supermarket selected</option>

            {locations.map(store => (
              <option key={store.id} value={store.id}>
                {store.name} - {store.town}
              </option>
            ))}
          </select>
        </label>

        <div
          role="log"
          aria-live="polite"
          className="bg-gray-50 border rounded-xl p-4 mt-5 h-80 overflow-y-auto space-y-4"
        >
          {messages.map((item, index) => (
            <div
              key={index}
              className={`flex ${
                item.sender === 'customer'
                  ? 'justify-end'
                  : 'justify-start'
              }`}
            >
              <div
                className={`max-w-[85%] p-3 rounded-xl ${
                  item.sender === 'customer'
                    ? 'bg-green-700 text-white'
                    : 'bg-gray-200 text-gray-800'
                }`}
              >
                <p className="text-xs font-bold mb-1">
                  {item.sender === 'customer'
                    ? 'You'
                    : 'FreshChoice Assistant'}
                </p>

                <p className="whitespace-pre-wrap break-words">
                  {item.text}
                </p>
              </div>
            </div>
          ))}

          {loading && (
            <p className="text-gray-500 text-sm">
              Assistant is responding...
            </p>
          )}
        </div>

        {error && (
          <p role="alert" className="text-red-600 mt-3">
            {error}
          </p>
        )}

        <form onSubmit={sendMessage} className="flex gap-3 mt-4">
          <input
            type="text"
            aria-label="Your message"
            placeholder="Type your question..."
            value={message}
            onChange={event => setMessage(event.target.value)}
            disabled={loading}
            className="flex-1 min-w-0 border rounded-lg p-3"
          />

          <button
            type="submit"
            disabled={loading || !message.trim()}
            className="bg-green-700 text-white px-6 py-3 rounded-lg hover:bg-green-900 disabled:opacity-50"
          >
            {loading ? 'Sending...' : 'Send'}
          </button>
        </form>
      </div>
    </section>
  )
}

export default Chatbot
