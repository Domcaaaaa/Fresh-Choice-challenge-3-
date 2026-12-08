
function CustomerDashboard({ customer, onNavigate, onLogout }) {
  const services = [
    {
      title: 'Shop',
      description: 'Browse products available at your supermarket.',
      page: 'shop',
      button: 'Start Shopping',
    },
    {
      title: 'Meal Planner',
      description: 'Discover personalized product recommendations.',
      page: 'meal-planner',
      button: 'Open Meal Planner',
    },
    {
      title: 'Customer Helper',
      description: 'Get help finding products and information.',
      page: 'chatbot',
      button: 'Get Help',
    },
    {
      title: 'My Preferences',
      description: 'Manage your dietary preferences and allergies.',
      page: 'preferences',
      button: 'Manage Preferences',
    },
  ]

  return (
    <div className="min-h-screen bg-green-50">
      <header className="bg-green-800 text-white p-5 flex justify-between items-center">
        <h1 className="text-2xl font-bold">
          FreshChoice
        </h1>

        <button
          type="button"
          onClick={onLogout}
          className="bg-white text-green-800 px-5 py-2 rounded-lg hover:bg-green-100"
        >
          Logout
        </button>
      </header>

      <main className="p-8">
        <h2 className="text-3xl font-bold text-green-900">
          Welcome, {customer.name}!
        </h2>

        <p className="text-gray-600 mt-2">
          Fresh choices, smarter shopping.
        </p>

        <h3 className="text-2xl font-bold text-green-900 mt-8 mb-5">
          How can we help you today?
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {services.map(service => (
            <section
              key={service.page}
              className="bg-white p-6 rounded-xl shadow flex flex-col"
            >
              <h4 className="text-xl font-bold text-green-800">
                {service.title}
              </h4>

              <p className="text-gray-600 mt-3 mb-5">
                {service.description}
              </p>

              <button
                type="button"
                onClick={() => onNavigate(service.page)}
                className="bg-green-700 text-white px-5 py-3 rounded-lg hover:bg-green-900 mt-auto"
              >
                {service.button}
              </button>
            </section>
          ))}
        </div>
      </main>
    </div>
  )
}

export default CustomerDashboard
