
import { useState } from 'react'

function Login({ role, onBack, onLogin }) {
  const isStaff = role === 'staff'

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState(false)

  async function handleLogin(event) {
    event.preventDefault()
    setLoading(true)
    setMessage('')
    setSuccess(false)

    try {
      const response = await fetch('/api/login', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ email, password })
      })

      const data = await response.json()

      if (!response.ok) {
        setMessage(data.error || 'Login failed')
        return
      }

      if (data.role !== (isStaff ? 'staff' : 'customer')) {
        setMessage('Please use the correct login page.')
        return
      }

      setSuccess(true)
      setMessage(`Welcome, ${data.name}!`)
    

      if (onLogin) {
        onLogin(data)
      }
    } catch {
      setMessage('Unable to connect to the backend.')
    } finally {
      setPassword('')
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-green-50 flex justify-center items-center p-6">
      <div className="bg-white p-8 rounded-2xl shadow-lg w-full max-w-md">
        <h2 className="text-3xl font-bold text-green-900 text-center">
          {isStaff ? 'Staff Login' : 'Customer Login'}
        </h2>

        <p className="text-center text-gray-600 mt-2">
          {isStaff
            ? 'Login to your FreshChoice staff account'
            : 'Login to your FreshChoice customer account'}
        </p>

        <form onSubmit={handleLogin} className="mt-8 space-y-5">
          <div>
            <label htmlFor="email" className="block font-medium mb-2">
              Email Address
            </label>
            <input
              id="email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
              placeholder="Enter your email"
              className="w-full border rounded-lg p-3"
            />
          </div>

          <div>
            <label htmlFor="password" className="block font-medium mb-2">
              Password
            </label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
              placeholder="Enter your password"
              className="w-full border rounded-lg p-3"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-green-700 text-white p-3 rounded-lg hover:bg-green-800 disabled:opacity-50"
          >
            {loading ? 'Logging in...' : 'Login'}
          </button>

          {message && (
            <p
              role="status"
              className={`text-center ${
                success ? 'text-green-700' : 'text-red-600'
              }`}
            >
              {message}
            </p>
          )}
        </form>

        <button
          type="button"
          onClick={onBack}
          className="block mx-auto mt-5 text-green-700 underline"
        >
          Back to homepage
        </button>
      </div>
    </div>
  )
}

export default Login
