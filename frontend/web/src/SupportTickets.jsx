import { useEffect, useState } from 'react'

const STATUSES = [
  { value: 'open', label: 'Open' },
  { value: 'in_progress', label: 'In progress' },
  { value: 'closed', label: 'Closed' },
]

const STATUS_STYLES = {
  open: 'bg-yellow-100 text-yellow-900',
  in_progress: 'bg-blue-100 text-blue-900',
  closed: 'bg-gray-200 text-gray-700',
}

// The server stores UTC times without a time zone.
function formatTime(value) {
  const iso = /[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`
  return new Date(iso).toLocaleString()
}

function statusLabel(value) {
  return STATUSES.find(status => status.value === value)?.label ?? value
}

function SupportTickets({ onBack, onLogout }) {
  const [tickets, setTickets] = useState([])
  const [filter, setFilter] = useState('open')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [savingId, setSavingId] = useState(null)
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    let active = true

    async function loadTickets() {
      setLoading(true)
      setError('')

      try {
        const query = filter ? `?status=${filter}` : ''
        const response = await fetch(`/api/tickets${query}`)
        const data = await response.json()

        if (!response.ok) {
          throw new Error(data.error || 'Unable to load tickets')
        }

        if (active) setTickets(data)
      } catch (err) {
        if (active) setError(err.message)
      } finally {
        if (active) setLoading(false)
      }
    }

    loadTickets()

    return () => {
      active = false
    }
  }, [filter, refresh])

  async function updateStatus(ticket, status) {
    setSavingId(ticket.id)
    setError('')

    try {
      const response = await fetch(`/api/tickets/${ticket.id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status }),
      })
      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.error || 'Unable to update ticket')
      }

      setRefresh(value => value + 1)
    } catch (err) {
      setError(err.message)
    } finally {
      setSavingId(null)
    }
  }

  return (
    <div className="min-h-screen bg-green-50">
      <header className="bg-green-800 text-white p-5 flex justify-between items-center gap-3">
        <h1 className="text-2xl font-bold">
          FreshChoice Staff
        </h1>

        <div className="flex gap-3">
          <button
            onClick={onBack}
            className="bg-white text-green-800 px-5 py-2 rounded-lg"
          >
            Inventory
          </button>

          <button
            onClick={onLogout}
            className="bg-white text-green-800 px-5 py-2 rounded-lg"
          >
            Logout
          </button>
        </div>
      </header>

      <main className="p-8 max-w-5xl mx-auto">
        <h2 className="text-3xl font-bold text-green-900">
          Support Tickets
        </h2>

        <p className="text-gray-600 mt-2">
          Questions the chatbot handed over to staff, newest first.
        </p>

        <div className="flex flex-wrap gap-2 mt-6">
          {[...STATUSES, { value: '', label: 'All' }].map(status => (
            <button
              key={status.value || 'all'}
              onClick={() => setFilter(status.value)}
              className={`px-4 py-2 rounded-lg border ${
                filter === status.value
                  ? 'bg-green-800 text-white border-green-800'
                  : 'bg-white text-green-800 border-green-800'
              }`}
            >
              {status.label}
            </button>
          ))}
        </div>

        {error && (
          <p role="alert" className="text-red-600 mt-4">
            {error}
          </p>
        )}

        {loading ? (
          <p className="text-gray-500 mt-6">Loading tickets...</p>
        ) : tickets.length === 0 ? (
          <p className="text-gray-500 mt-6">No tickets here.</p>
        ) : (
          <ul className="space-y-4 mt-6">
            {tickets.map(ticket => (
              <li key={ticket.id} className="bg-white rounded-xl shadow p-5">
                <div className="flex flex-wrap justify-between gap-2">
                  <p className="font-bold text-green-900">
                    Ticket #{ticket.id}
                    <span className="font-normal text-gray-500">
                      {' '}·{' '}
                      {ticket.customer_id
                        ? `Customer ${ticket.customer_id}`
                        : 'Guest'}
                      {' '}·{' '}
                      {formatTime(ticket.created_at)}
                    </span>
                  </p>

                  <span
                    className={`text-sm px-3 py-1 rounded-full ${
                      STATUS_STYLES[ticket.status] ?? 'bg-gray-100'
                    }`}
                  >
                    {statusLabel(ticket.status)}
                  </span>
                </div>

                <p className="mt-3 whitespace-pre-wrap break-words">
                  {ticket.message}
                </p>

                <div className="flex flex-wrap gap-2 mt-4">
                  {STATUSES.filter(status => status.value !== ticket.status).map(status => (
                    <button
                      key={status.value}
                      onClick={() => updateStatus(ticket, status.value)}
                      disabled={savingId === ticket.id}
                      className="text-sm border border-green-800 text-green-800 px-3 py-1 rounded-lg hover:bg-green-50 disabled:opacity-50"
                    >
                      Mark {status.label.toLowerCase()}
                    </button>
                  ))}
                </div>
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  )
}

export default SupportTickets
