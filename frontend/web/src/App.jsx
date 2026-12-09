
import { useState } from 'react'
import Login from './Login'
import Inventory from './Inventory'
import CustomerDashboard from './CustomerDashboard'
import Shop from './Shop'
import CustomerHelp from './CustomerHelp'
import Preferences from './Preferences'
import MealPlanner from './MealPlanner'
import SupportTickets from './SupportTickets'

function App() {
  const [page, setPage] = useState('home')
  const [customer, setCustomer] = useState(null)
  function openMealPlanner() {
  if (customer) {
    setPage('meal-planner')
  } else {
    const confirmed = window.confirm(
      'Please log in to your customer account to use the Meal Planner and receive personalized meal suggestions.'
    )

    if (confirmed) {
      setPage('customer-login')
    }
  }
}

  if (page === 'customer-login') {
    return (
      <Login
        role="customer"
        onBack={() => setPage('home')}
       onLogin={data => {
        setCustomer(data)
        setPage('customer-dashboard')
      }}
    />
  )
}
if (page === 'shop') {
  return (
    <Shop
      onBack={() => setPage(customer ? 'customer-dashboard' : 'home')}
      backLabel={customer ? 'Back to Dashboard' : 'Back to Homepage'}
    />
  )
}
if (page === 'chatbot') {
  return (
    <CustomerHelp
    customer={customer}
      onBack={() => setPage(customer ? 'customer-dashboard' : 'home')}
      backLabel={customer ? 'Back to Dashboard' : 'Back to Homepage'}
    />
  )
}
if (page === 'meal-planner' && customer) {
  return (
    <MealPlanner
      customer={customer}
      onBack={() => setPage('customer-dashboard')}
      onPreferences={() => setPage('preferences')}
    />
  )
}
if (page === 'preferences' && customer) {
  return (
    <Preferences
      customer={customer}
      onBack={() => setPage('customer-dashboard')}
    />
  )
}
 if (page === 'customer-dashboard' && customer) {
  return (
    <CustomerDashboard
      customer={customer}
      onNavigate={nextPage => setPage(nextPage)}
      onLogout={() => {
        setCustomer(null)
        setPage('home')
      }}
    />
  )
}   
  

  if (page === 'staff-login') {
  return (
    <Login
      role="staff"
      onBack={() => setPage('home')}
      onLogin={() => setPage('inventory')}
    />
  )
}

if (page === 'inventory') {
  return (
    <Inventory
      onLogout={() => setPage('home')}
      onTickets={() => setPage('tickets')}
    />
  )
}

if (page === 'tickets') {
  return (
    <SupportTickets
      onBack={() => setPage('inventory')}
      onLogout={() => setPage('home')}
    />
  )
}

  return (
    <div className="min-h-screen bg-green-50">
      {/* Header */}
      <header className="bg-green-800 text-white p-5 w-full">
        <nav className="flex flex-row justify-between items-center w-full">
          <h1 className="text-2xl font-bold">
            FreshChoice
          </h1>

          <div className="flex flex-row items-center gap-6">
            <button
  type="button"
  onClick={() => setPage('shop')}
  className="hover:underline"
>
  Groceries
</button>
            <button
  type="button"
  onClick={openMealPlanner}
  className="hover:underline"
>
  Meal Planner
</button>
            <button
  type="button"
  onClick={() => setPage('chatbot')}
  className="hover:underline"
>
  Help
</button>

            <button
              type="button"
              onClick={() => setPage('customer-login')}
              className="bg-white text-green-800 px-5 py-2 rounded-lg hover:bg-green-100"
            >
              Customer Login
            </button>

            <button
              type="button"
              onClick={() => setPage('staff-login')}
              className="bg-white text-green-800 px-5 py-2 rounded-lg hover:bg-green-100"
            >
              Staff Login
            </button>
          </div>
        </nav>
      </header>

      
      <main className="p-10">
        <h2 className="text-4xl font-bold text-green-900">
          Supermarket FreshChoice
        </h2>

        <p className="text-green-800 mt-4 text-lg">
          Fresh choices, smarter shopping.
        </p>

        {/* Main buttons */}
        <div className="flex gap-5 mt-8">
          <button
            type="button"
            onClick={() => setPage('shop')}
            className="bg-green-700 text-white px-10 py-5 rounded-xl hover:bg-green-900"
          >
            SHOP
          </button>

          <button
            type="button"
            onClick={openMealPlanner}
            className="bg-white text-green-800 px-10 py-5 rounded-xl border border-green-700 hover:bg-green-100"
          >
            MEAL PLANNER
          </button>
        </div>
      </main>

      {/* Main sections */}
      <section className="px-10 py-5">
        <h2 className="text-2xl font-bold text-green-900 mb-5">
          How can we help you?
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <button
            type="button"
            onClick={() => setPage('shop')}
            className="text-left bg-white p-6 rounded-xl shadow hover:bg-green-100 transition"
          >
            <h3 className="font-bold text-xl text-green-800">
              Collect
            </h3>
            <p className="mt-2">
              Collect your groceries at your nearest store
            </p>
          </button>

          <button
            type="button"
            onClick={openMealPlanner}
            className="text-left bg-white p-6 rounded-xl shadow hover:bg-green-100 transition"
          >
            <h3 className="font-bold text-xl text-green-800">
              Meal Planner
            </h3>
            <p className="mt-2">
              Find the right meal for you!
            </p>
          </button>

          <button
            type="button"
            onClick={() => setPage('chatbot')}
            className="text-left bg-white p-6 rounded-xl shadow hover:bg-green-100 transition"
          >
            <h3 className="font-bold text-xl text-green-800">
              Customer Helper
            </h3>
            <p className="mt-2">
              Get help finding products and information
            </p>
          </button>
        </div>
      </section>


      

 
 
      {/* Staff section */}
      <section className="px-10 py-8">
        <h2 className="text-2xl font-bold text-green-900 mb-5">
          Staff
        </h2>

       <button
  type="button"
  onClick={() => setPage('staff-login')}
  className="w-full text-left bg-white p-6 rounded-xl shadow hover:bg-green-100 transition"
>
  <h3 className="font-bold text-xl text-green-800">
    Staff Inventory
  </h3>

  <p className="mt-2">
    Manage Stock
  </p>
</button>
</section>


      {/* Footer */}
      <footer className="bg-green-800 text-white p-5 text-center mt-10">
        <p></p>
      </footer>
    </div>
  )
}

export default App
