import { useState } from 'react';
import { BookingPage } from './pages/BookingPage';
import { MyBookingsPage } from './pages/MyBookingsPage';

type ActivePage = 'booking' | 'my-bookings';

function App() {
  const [activePage, setActivePage] = useState<ActivePage>('booking');

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="container app-header__inner">
          <div className="app-brand">
            <span className="app-brand__dot" />
            <span>Clinic Management System</span>
          </div>

          <nav className="app-nav">
            <button
              type="button"
              className={`btn btn--sm ${activePage === 'booking' ? 'btn--primary' : 'btn--ghost'}`}
              onClick={() => setActivePage('booking')}
            >
              Запис до лікаря
            </button>
            <button
              type="button"
              className={`btn btn--sm ${activePage === 'my-bookings' ? 'btn--primary' : 'btn--ghost'}`}
              onClick={() => setActivePage('my-bookings')}
            >
              Мої записи
            </button>
          </nav>
        </div>
      </header>

      <main className="app-main">
        {activePage === 'booking' ? <BookingPage /> : <MyBookingsPage />}
      </main>
    </div>
  );
}

export default App;