//https://tailwindcss.com/docs/styling-with-utility-classes
function App() {
  return (
    <div className="min-h-screen bg-green-50">
 {/*header*/}
      <header className="bg-green-800 text-white p-5 w-full">
        <nav className="flex flex-row justify-between items-center w-full">

          <h1 className="text-2xl font-bold">
            FreshChoice
          </h1>
{/*add links later*/}
          <div className="flex flex-row gap-10">
            <a href="#">Groceries</a>
            <a href="#">Meal Planner</a>
            <a href="#">Help</a>
          </div>

        </nav>
      </header>

  
      <main className="p-10">

        <h2 className="text-4xl font-bold text-green-900">
          Supermarket FreshChoice
        </h2>

        <p className="text-green-800 mt-4 text-lg">
          PLACEHOLDER SLOGAN
        </p>

main buttons
        <div className="flex gap-5 mt-8">

          <button className="bg-green-700 text-white px-10 py-5 rounded-xl hover:bg-green-900">
            SHOP
          </button>

          <button className="bg-white text-green-800 px-10 py-5 rounded-xl border border-green-700 hover:bg-green-100">
            MEAL PLANNER
          </button>

        </div>

      </main>

      {/*main bits also add links here*/}
      <section className="px-10 py-5">

        <h2 className="text-2xl font-bold text-green-900 mb-5">
          How can we help you?
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">

          <div className="bg-white p-6 rounded-xl shadow">
            <h3 className="font-bold text-xl text-green-800">
              Collect
            </h3>
            <p className="mt-2">
              Collect your groceries at your nearest store
            </p>
          </div>

          <div className="bg-white p-6 rounded-xl shadow">
            <h3 className="font-bold text-xl text-green-800">
              Meal Planner
            </h3>
            <p className="mt-2">
              Find the right meal for you!
            </p>
          </div>

          <div className="bg-white p-6 rounded-xl shadow">
            <h3 className="font-bold text-xl text-green-800">
              Customer Helper
            </h3>
            <p className="mt-2">
              Get help finding products and information
            </p>
          </div>

        </div>

      </section>

    
      <section className="px-10 py-8">

        <h2 className="text-2xl font-bold text-green-900 mb-5">
          Staff
        </h2>

        <div className="bg-white p-6 rounded-xl shadow">

          <h3 className="font-bold text-xl text-green-800">
            Staff Inventory
          </h3>

          <p className="mt-2">
            Manage Stock
          </p>

        </div>

      </section>

      {/*footer*/}
      <footer className="bg-green-800 text-white p-5 text-center mt-10">
        <p></p>
      </footer>

    </div>
  );
}

export default App;
